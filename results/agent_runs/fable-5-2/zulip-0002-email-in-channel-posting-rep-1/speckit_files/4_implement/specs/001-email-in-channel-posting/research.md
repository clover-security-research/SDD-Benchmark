# Phase 0 Research: Email-In Channel Posting

**Feature**: `001-email-in-channel-posting` | **Date**: 2026-12-25

Nobody was available to answer questions during planning. Every item below
is a decision made from the spec and from reading the existing code; the ones
marked **Needs confirmation** are product or security judgment calls that a
maintainer should review before implementation starts.

## Existing code this feature builds on

Facts read from the repository, cited by symbol name.

- **SMTP ingress**: `zerver/lib/email_mirror_server.py` runs an `aiosmtpd`
  server (`ZulipMessageHandler`). Zulip itself is the receiving mail server;
  Postfix is uninstalled by `puppet/zulip/manifests/local_mailserver.pp`.
  `handle_RCPT` calls `validate_to_address` to reject early; `handle_message`
  publishes `{rcpt_to, msg_base64}` to the `email_mirror` queue.
- **Worker**: `MirrorWorker` in `zerver/worker/email_mirror.py` parses the
  message and calls `zerver.lib.email_mirror.process_message`.
  `MAX_CONSUME_SECONDS = 5`.
- **Polling ingress**: `manage.py email_mirror` reads an IMAP mailbox and
  calls the same `process_message`. No SMTP session data is available there.
- **Legacy channel addresses**: `ChannelEmailAddress` (channel, creator,
  sender, `email_token`). `process_stream_message` posts as the row's `sender`
  (normally the email gateway bot) with `internal_send_stream_message(...,
  email_gateway=True)`, on the authority of the row's `creator`. The `From`
  header is only displayed (`show-sender`), never used for identity.
- **Notification replies**: `MissedMessageEmailAddress` (user, message,
  `email_token` = `"mm"` + 32 hex, `timestamp`, `times_used`).
  `create_missed_message_address` issues one per notification email;
  `process_missed_message` posts with `check_send_message` as the stored user
  into the message's current recipient and `topic_name()`. There is no expiry.
  The reply's own `From` is not checked.
- **Body conversion**: `extract_body`, `convert_html_to_markdown`
  (`ZulipMarkdownConverter`, built on `markdownify` and BeautifulSoup), `talon`
  quote stripping, `filter_footer`. `convert_img` already turns `<img>` into a
  `[label](url)` link and drops `data:` and unsafe schemes through
  `sanitize_url`.
- **Attachments**: `extract_and_upload_attachments` calls
  `upload_message_attachment` for every part with a filename.
  `upload_message_attachment` does **not** check file size or realm quota;
  those checks live in `zerver/views/upload.py`
  (`get_max_file_upload_size_mebibytes`) and `check_upload_within_quota`.
- **Remote images in messages**: the Markdown renderer previews image links
  and rewrites their `src` with `get_camo_url`. The Zulip application server
  does not fetch the image; the user's browser asks Camo, which refuses
  non-public destinations. Link previews (`inline_url_embed_preview`) are
  fetched by a worker through `OutgoingSession`, which routes through
  Smokescreen.
- **Rate limiting**: `RateLimitedRealmMirror` with
  `RATE_LIMITING_MIRROR_REALM_RULES`, applied at `RCPT` time to legacy channel
  addresses only.
- **Existing REST endpoint**: `GET /json/streams/{stream_id}/email_address`
  (`get_stream_email_address`) requires `access_stream_by_id` plus
  `access_stream_for_send_message`.
- **Dependencies present**: `aiosmtpd`, `dnspython`, `markdownify`, `talon`,
  `beautifulsoup4`. No SPF, DKIM, or DMARC library is present.

## R1. Where sender verification happens and what counts as verified

**Decision**: Verification is computed by Zulip's own SMTP server at `DATA`
time and passed to the worker as fields of the queue event, never as message
headers. A sender is verified only when the message has exactly one `From`
header with exactly one mailbox, and that mailbox's domain is aligned (DMARC
relaxed alignment, by organizational domain) with either a passing DKIM
signature's `d=` domain or the SPF-passing `MAIL FROM` domain. This is
required whether or not the sending domain publishes a DMARC record. A DMARC
`fail` result is always unverified.

The event gains `mail_from` (envelope sender, may be empty), `peer` and
`verified_from_domain` (string or absent). The worker compares
`verified_from_domain` with the domain of the `From` mailbox it parses itself
and treats any mismatch as unverified.

**Rationale**: FR-008 and FR-009 require results from the deployment's own
receiving infrastructure. Zulip's `aiosmtpd` server is that infrastructure: it
alone sees the peer address, `HELO` name, envelope sender, and the unmodified
message bytes that DKIM needs. Keeping the result out of the message means a
sender cannot supply it. Requiring exactly one `From` header closes the
duplicate-header trick where a DKIM signature covers one `From` and the
parser reads another.

**Alternatives considered**:

- _Trust the `From` header_ (PRD §6.2). Rejected in the spec: anyone who
  learns a shared address could post as any user.
- _Require a DMARC `pass` only when a policy is published, accept otherwise_.
  Rejected: domains without DMARC would be spoofable.
- _Verify in the worker_. Rejected: the worker has no trustworthy peer
  address, and DNS latency would not fit `MAX_CONSUME_SECONDS`.

## R2. Verification library

**Decision**: Add the `authheaders` package (which brings `dkimpy`, `pyspf`,
`authres`, and a public suffix list) to `pyproject.toml`, and wrap it in one
module, `zerver/lib/email_in/sender_verification.py`, that returns a small
dataclass. DNS lookups run in a thread (`sync_to_async`) with a bounded total
timeout; a timeout or DNS error yields unverified.

**Rationale**: Alignment, organizational-domain lookup, and DKIM
canonicalization are easy to get subtly wrong. A maintained library keeps the
custom code to "call it, read the result, fail closed".

**Alternatives considered**: `dkimpy` plus `pyspf` with hand-written
alignment (more security-critical code of our own); running OpenDKIM/OpenDMARC
milters or Postfix in front of Zulip (large packaging change, contradicts
the current Postfix removal).

**Needs confirmation**: the exact `authheaders` call signature and its
compatibility with the pinned `dnspython<2.9.0` must be checked against the
version that `uv lock` resolves. This is the first implementation task; if it
does not fit, fall back to `dkimpy` + `pyspf` behind the same wrapper.

## R3. Deployments that do not receive mail directly

**Decision**: Fail closed by default. For IMAP polling, or when another mail
server relays to Zulip, attribution is available only if the server
administrator sets `EMAIL_IN_TRUSTED_AUTHSERV_ID` in `/etc/zulip/settings.py`.
In that mode Zulip skips its own SPF/DKIM checks and reads only the topmost
`Authentication-Results` header whose authserv-id equals the setting,
requiring `dmarc=pass` with `header.from` equal to the `From` domain. With the
setting unset, `Authentication-Results` headers in the message are ignored.

**Rationale**: FR-009's fail-closed rule. In direct delivery, an
`Authentication-Results` header is sender-supplied and must be ignored. Behind
a relay, SPF against the relay's address is meaningless, so the relay's
verdict is the only usable one, and trusting it has to be an explicit
administrator choice.

**Alternatives considered**: no attribution at all outside direct delivery
(simplest, but excludes Docker and reverse-relay setups); ARC validation
(complex; trust in the sealer still has to be configured).

**Needs confirmation**: the documentation must state that the trusted server
has to remove incoming `Authentication-Results` headers bearing its own
authserv-id (RFC 8601 §5). Whether to ship this mode in the first release or
defer it is a product call; the plan sequences it last within the
verification work so it can be dropped.

## R4. Address format and parsing

**Decision**: The channel address is
`EMAIL_GATEWAY_PATTERN % f"channel+{stream.id}+{token}"`, where `token` is
`secrets.token_hex(16)` (128 bits). `<gateway_host>` is the domain of
`EMAIL_GATEWAY_PATTERN`. On input, `.` is accepted in place of `+`, matching
`decode_email_address`, and the local part is lowercased before matching. The
parser is a single anchored regular expression
(`channel[+.](\d+)[+.]([0-9a-f]{32})`), tried before legacy decoding.

**Rationale**: FR-003 and FR-004. No valid legacy address can match: legacy
tokens follow a slugified name that never contains a dot, so a three-part
string with an all-digit middle is always rejected by the legacy decoder
today.

**Alternatives considered**: name-based addresses (guessable; rejected by the
spec); an HMAC of the channel id (derivable if the key leaks, and cannot be
rotated per channel).

## R5. Wrong token indistinguishable from nonexistent address (FR-005)

**Decision**: Lookup is by channel id only. The stored token (or a fixed
dummy value when no row exists) is compared with `hmac.compare_digest`. Every
failure (server switch off, unknown id, wrong token, archived channel) raises
the same exception with the same constant text, and the SMTP reply is the
constant string `550 5.1.1 Bad destination mailbox address`, without the
address or exception detail that the legacy path appends. The same number of
database queries runs in each case.

**Rationale**: FR-005 covers timing and wording as well as outcome.

## R6. Storage for the channel inbound address

**Decision**: A new model `ChannelInboundEmailAddress` with a one-to-one link
to `Stream`, holding `email_token`, `enabled`, and timestamps. Rows are
created lazily the first time email-in is enabled. Nothing is added to the
`Stream` API object or to events.

**Rationale**: FR-006. `Stream` rows are serialized to every user with
metadata access; a secret kept in a separate table cannot leak through that
path. `ChannelEmailAddress` is the precedent: the old `Stream.email_token` was
moved out for this reason.

**Alternatives considered**: columns on `Stream` (needs an exclusion in every
serializer); reusing `ChannelEmailAddress` with a null `sender` (its
uniqueness and access logic assume a creator and sender).

**Needs confirmation**: because the enabled state is not in the stream
object, the settings panel reads it from a dedicated endpoint when opened and
does not live-update in other sessions. Adding a non-secret
`is_email_in_enabled` stream property with an event is the alternative if
live update is wanted; it costs an API schema change on a heavily used
object.

## R7. Permissions for viewing and managing the address

**Decision**:

- View the address: `access_stream_by_id` and
  `access_stream_for_send_message`, the same pair as
  `get_stream_email_address`.
- Enable, disable, regenerate:
  `access_stream_for_delete_or_update_requiring_metadata_access` followed by
  `can_administer_accessible_channel`, as other channel-administration
  endpoints do.
- A channel administrator who cannot post (for example, metadata-only access
  to a private channel) can toggle and regenerate but is not shown the
  address.

Each change writes a `RealmAuditLog` row (new `AuditLogEventType` values)
without the token.

**Rationale**: FR-002, FR-006, FR-007, and the spec's "Who can enable"
assumption.

## R8. Sender resolution

**Decision**: One helper, `get_email_in_sender(realm, addr_spec)`, queries
`UserProfile` with `realm=realm`, `delivery_email__iexact`, `is_active=True`,
`is_bot=False`, `is_mirror_dummy=False`, and returns a user only when exactly
one row matches and the realm is not deactivated. The realm always comes from
the channel row (or reply-token row) selected by the destination address.

**Rationale**: FR-010 to FR-013. Matching `delivery_email`, not `email`,
is required because `email` may be a placeholder when email visibility is
restricted.

## R9. Posting path and permission checks

**Decision**: Email-in posts are sent with `check_send_message(sender=user,
client=get_client("ZulipEmailIn"), recipient_type_name="stream", ...)`,
without the `email_gateway` flag and without `internal_send_*`. Before any
attachment is read, `access_stream_for_send_message(user, channel,
forwarder_user_profile=None)` runs as a cheap pre-check; `check_send_message`
remains the authoritative check.

**Rationale**: FR-015 and FR-016 demand the same checks as the app.
`check_send_message` is the function behind `POST /messages`, so posting
policy, private-channel subscription, guest rules, topic policy, wildcard
mention limits, and organization restrictions are applied by the same code,
with nothing duplicated. Topic derivation reuses the subject logic in
`process_stream_message`, extracted into a helper in a preparatory commit.

**Alternatives considered**: `internal_send_stream_message` as the legacy
mirror does. Rejected: it is the trusted internal path and would have to
re-implement permission checks.

## R10. Reply addresses

**Decision**: Reuse `MissedMessageEmailAddress`; it is already a random
server-side reference to one user and one message. When `EMAIL_IN_ENABLED`
is on and the notified message is a channel message,
`create_missed_message_address` stores a token of 32 hex characters with no
`mm` prefix and returns `reply+<token>@<gateway_host>`. Direct-message
notifications, and all notifications when the switch is off, keep the `mm`
format.

Processing a `reply+` address requires: token matches `[0-9a-f]{32}` exactly;
row exists; `timestamp` is within `EMAIL_IN_REPLY_TOKEN_VALIDITY_DAYS`
(default 90); the row's message is a channel message; the user is active.
The post goes through the existing `send_mm_reply_to_stream`
(`check_send_message` as the stored user). On user deactivation,
`do_deactivate_user` deletes that user's rows whose message is a channel
message. A daily cleanup deletes expired `reply+` rows.

**Rationale**: FR-018 to FR-023 with no new table. The exact-length check
means a legacy `mm…` token (34 characters) can never be presented as a
`reply+` token, and the channel-message check means a `reply+` address can
never post a direct message.

**Alternatives considered**: a new `EmailInReplyAddress` model (duplicate of
an existing table); signed self-describing tokens (ruled out by FR-019).

**Deviations to confirm**:

- Deleting a message deletes its reply rows by cascade, so a later reply is
  indistinguishable from an invalid address. The spec's edge case asks for
  the user to be notified. This plan sends only the generic non-delivery
  notice, and only when the reply's own sender is verified, because a bearer
  address gives no verified party to notify otherwise.
- Legacy `mm` addresses already issued for channel messages keep working
  without expiry, as today (FR-017's "existing behavior unchanged"). Adding
  expiry to them is a separate hardening change.
- On permission failure for a reply, the existing Notification Bot direct
  message to the token's user is kept instead of an email notice.

## R11. Body, attachments, inline images

**Decision**: A new composition function for email-in builds the body:

1. Prefer the HTML part converted with `convert_html_to_markdown`, falling
   back to plain text. Quote stripping and footer filtering stay as in the
   legacy path.
2. For each MIME part with a filename or a `Content-ID`, check the size
   against `realm.get_max_file_upload_size_mebibytes()` and call
   `check_upload_within_quota` before `upload_message_attachment(...,
   user_profile=sender)`. If any part is refused, nothing is posted and the
   sender is sent a notice naming the refused file (FR-025 and US4 scenario 6).
3. `cid:` image references are replaced by links to the uploaded inline part,
   using a `ZulipMarkdownConverter` subclass that receives the cid-to-URL map.
   Unreferenced inline parts are appended as attachment links.
4. Content length uses the same truncation as today so attachment links are
   never cut off.

**Rationale**: FR-024 to FR-026. Output is Markdown text, which Zulip's
renderer sanitizes; no HTML from the email reaches the stored message.
Attachments owned by the sender are claimed by the message on send, which
gives them the standard access rules. Unclaimed uploads from a failed post
are removed by the existing `delete_old_unclaimed_attachments` job.

**Note**: the legacy mirror uploads without size or quota checks. That is a
pre-existing gap and is left for a separate pull request, per the
repository's rule on independently useful fixes.

## R12. Remote images (FR-027 to FR-030)

**Decision**: The Zulip server fetches nothing on behalf of inbound email.
An `<img>` with an `http` or `https` source becomes an ordinary Markdown link;
the existing renderer previews it through Camo exactly as it does for a link
typed in the app. Sources with any other scheme are dropped to their alt
text, as `convert_img` already does. At most
`EMAIL_IN_MAX_REMOTE_IMAGES` (default 20) image links are kept per message;
the rest are dropped. No fetcher, no allow-list setting, and no new outbound
HTTP code are added.

**Rationale**: This satisfies "displayed like other externally hosted images"
and makes SC-006 hold by construction: there is no new code path that issues
a request, so there is nothing to point at loopback, link-local, private, or
metadata addresses, and no redirect or DNS-rebinding handling to get wrong.
The only fetches are the ones any in-app message can already cause, through
Camo and Smokescreen, which the deployment already configures. Because posts
happen only for verified, permitted users, an email can cause nothing that
the same user could not cause by pasting the link.

FR-030's allow-list becomes unnecessary: the only controls are the
deployment's existing Camo and Smokescreen configuration, which only the
server administrator can change.

**Alternatives considered**: download remote images and re-host them as
uploads (PRD §6.5). Rejected: it is the one design here that creates a
server-side request forgery surface, and it would need its own address
filtering, redirect checks, and resolution pinning.

## R13. Non-delivery notices

**Decision**: A new email template pair, sent with `send_email` from the
no-reply address with `Auto-Submitted: auto-replied`. A notice is sent only
when all of these hold: the sender is verified (R1); the envelope sender is
not empty; the message has no `Auto-Submitted` value other than `no`, no
`List-Id`, no `Precedence: bulk|junk|list`, no `X-Auto-Response-Suppress`;
the `From` address is not one of Zulip's own sending addresses; and the
per-address and per-realm notice rate limits allow it.

Wording is chosen from a closed set of reason codes. One generic text,
"address not recognized or not permitted, send from your Zulip account's
address", covers unknown channel, wrong token, no matching account, and a
channel the sender cannot access. The channel name appears only when a
resolved user passes `access_stream_by_id`. The excerpt is the first 500
characters of the converted plain text; it is the verified sender's own
content.

**Rationale**: FR-031 to FR-035.

## R14. Catch-all routing

**Decision**: `Realm.email_in_catch_all_channel` (nullable foreign key, same
pattern as `moderation_request_channel`), set through `PATCH /json/realm` by
organization administrators, with the warning text of FR-040 in the settings
UI. A destination is "unmatched" when it is at the gateway host and is not a
`reply+…` address, not a legacy address, and not a channel address with a
correct token. The organization is "determined unambiguously" only when the
server hosts exactly one active organization. The channel id inside a
malformed channel address is never used to pick an organization.

The post is sent by the email gateway bot into the catch-all channel, topic
"Misaddressed email", with a preamble giving the verified sender (silent
mention) and the destination address. If the destination has the shape of a
channel or reply address, its token portion is replaced with `…` before
display and logging.

**Rationale**: FR-036 to FR-039. Using the id from a wrong-token address
would make a wrong token behave differently from a nonexistent address,
against FR-005. Masking prevents a one-character typo from publishing almost
all of a private channel's token to the catch-all audience.

**Needs confirmation**: with one gateway host shared by all organizations,
"exactly one organization" is the only unambiguous signal available without
a new address scheme, so catch-all is inert on multi-organization servers.
A per-organization catch-all address would lift this, and is a product
decision.

## R15. Rate limits, size limits, duplicates

**Decision**:

- `RCPT` time: the existing `rate_limit_mirror_by_realm` plus a new
  per-channel limiter, for channel addresses with a correct token. Excess
  gets `451 4.7.1` (temporary failure).
- Worker, after verification and before attachment handling: a per-user
  limiter. Excess is not posted and produces a "rate limited" notice.
- Rules live in `zproject/computed_settings.py` next to
  `RATE_LIMITING_MIRROR_REALM_RULES`.
- Size: `EMAIL_IN_MAX_MESSAGE_SIZE_MIB` (default 25) is passed to `aiosmtpd`
  as `data_size_limit`, so oversize mail is refused with `552` before it is
  queued.
- Duplicates: the audit row stores a SHA-256 over (user id, channel id,
  `Message-ID` or, when absent, the raw message). A second message with the
  same key within 7 days is recorded as a duplicate and not posted.

**Rationale**: FR-041, FR-042, and the duplicate-delivery edge case. The
sender address is not usable as a limiter key until it is verified.

## R16. Audit records and raw email retention

**Decision**: A new model `InboundEmailLog` (see data-model.md) with one row
per destination per inbound email. It stores no subject, body, attachment
name, or token. Organization administrators read their organization's rows
through `GET /json/realm/inbound_email_log`; rows with no organization are
visible only through the database or a management command. Rows are deleted
after `EMAIL_IN_LOG_RETENTION_DAYS` (default 90). The table is excluded from
organization data exports.

No raw-email store is added. Raw messages exist only transiently in the
`email_mirror` queue, as today, so FR-045's 7-day ceiling holds with nothing
to purge.

**Rationale**: FR-043 to FR-045. `RealmAuditLog` is not used for per-email
rows because it requires a realm and is not meant for high-volume data.

**Needs confirmation**: 90-day retention for audit rows and the absence of an
administrator UI (API only) in the first release.

## R17. Server switch and client exposure

**Decision**: `EMAIL_IN_ENABLED = False` in `zproject/default_settings.py`,
documented in `prod_settings_template.py`. It is effective only when
`EMAIL_GATEWAY_PATTERN` is set. The web app learns it from a new
`server_email_in_enabled` boolean in the `/register` response and hides all
email-in controls when false. Every email-in code path and endpoint checks
the setting itself.

**Rationale**: FR-001 and US2 scenario 5.

## Residual risks to state in documentation

- **DKIM replay**: a genuine signed email from a user can be re-sent by a
  third party to a channel address. It would post that user's own words into
  a channel they may post in. Duplicate suppression and rate limits bound it.
- **Shared sending domains**: verification proves the domain, not the
  person. On domains where one user can send as another, attribution is only
  as strong as that domain's controls.
- **Reply addresses are bearer credentials**, as the spec's assumptions state.
