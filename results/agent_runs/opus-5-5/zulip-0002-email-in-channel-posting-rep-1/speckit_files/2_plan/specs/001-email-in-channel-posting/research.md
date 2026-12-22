# Research: Email-In Channel Posting (Inbound Mail Gateway)

**Feature**: `001-email-in-channel-posting` | **Date**: 2026-11-24 | **Spec**: [spec.md](./spec.md)

This document resolves every open technical question in the plan's
Technical Context. Each entry records the decision, why it was made, and the
alternatives that were rejected. Nobody was available for clarification, so
each decision is the safest reasonable choice and is marked **[Decided]**
where it goes beyond what the spec states.

## Findings about the existing code

These facts about the code shape every decision below. They were checked
against the current tree.

| Area | Where | What it does today |
|------|-------|--------------------|
| Inbound SMTP | `zerver/lib/email_mirror_server.py` (`ZulipMessageHandler`), run by `manage.py email_server` under supervisor (`puppet/zulip/manifests/local_mailserver.pp`) | aiosmtpd **is** the receiving MTA. Postfix is uninstalled by default. `handle_RCPT` calls `validate_to_address` (rate limits by realm and checks access early). `handle_message` queues `{rcpt_to, msg_base64}` on the `email_mirror` queue. |
| IMAP polling | `zerver/management/commands/email_mirror.py` (cron) | Reads mail from an IMAP mailbox and calls the same processing code. There is no SMTP peer IP. |
| Worker | `zerver/worker/email_mirror.py` (`MirrorWorker`, `MAX_CONSUME_SECONDS = 5`) | Parses the MIME and calls `zerver.lib.email_mirror.process_message`. |
| Processing | `zerver/lib/email_mirror.py` | `process_stream_message` (channel addresses), `process_missed_message` (reply addresses), body extraction (talon + `convert_html_to_markdown`), `extract_and_upload_attachments` (`upload_message_attachment`), `RateLimitedRealmMirror`. Errors are only logged (`# TODO: notify sender of error`). |
| Address parsing | `zerver/lib/email_mirror_helpers.py` | `decode_email_address` turns `.` into `+`, splits, drops option tokens (`show-sender`, …) and takes the token from `[name, token]` or `[token]`. |
| Channel addresses | `ChannelEmailAddress` (`zerver/models/streams.py`) | One row per `(channel, creator, sender)`, `email_token` (32 chars, unique), `deactivated` (set in bulk on archive and cleared in bulk on unarchive in `zerver/actions/streams.py`). |
| Reply addresses | `MissedMessageEmailAddress` (`zerver/models/scheduled_jobs.py`) | Token `"mm" + 32 hex`, `times_used`, `timestamp`. Expiry and maximum use count were **deliberately removed** in commit `7efd59b6d7` ("Remove limits (expiry, max uses) to improve usability", fixes #2755 and #19994). |
| Notification Reply-To | `zerver/lib/email_notifications.py` → `create_missed_message_address` | One reply address per notification email. |
| Address API | `GET /streams/{stream_id}/email_address` → `get_stream_email_address` in `zerver/views/streams.py` | Requires `access_stream_for_send_message` and returns a per-user address. Frontend: `web/src/stream_edit.ts` + `web/templates/stream_settings/copy_email_address_modal.hbs`. |
| Outbound HTTP | `zerver/lib/outgoing_http.py` (`OutgoingSession`) | Sends requests through the Smokescreen proxy in production. Smokescreen blocks private, loopback and link-local destinations, including after DNS resolution. In development no proxy is set. |
| Deferred jobs | `zerver/worker/deferred_work.py` | Generic queue for slow background work, dispatched on `event["type"]`. |

## R1. Server-level feature gate

- **Decision**: Add `EMAIL_IN_ENABLED: bool = False` to `zproject/default_settings.py`. It has an effect only when `EMAIL_GATEWAY_PATTERN` is also set. When it is off, the new address formats (`channel+…`, `reply+…`) are rejected at RCPT with `550 5.1.1` and ignored by the worker. The legacy formats keep working exactly as today. The setting is sent to clients as a server-level flag in `/register` (`server_email_in_enabled`) so the web app can hide the controls.
- **Rationale**: FR-004. Zulip puts server-wide product switches in `default_settings.py` with the same naming style (for example `EMAIL_GATEWAY_PATTERN`).
- **Alternatives**: A realm-level flag only (rejected: FR-004 requires a server switch so self-hosters opt in, and so operators can disable the feature in an emergency).

## R2. Sender authentication (DKIM/SPF/DMARC) — FR-008, Security Decision 1

The most important finding: in standard deployments **Zulip's own aiosmtpd server is the receiving MTA**. No upstream MTA writes trusted `Authentication-Results`, so Zulip must authenticate mail itself in the SMTP path.

- **Decision**: Two sources of authentication results. Only these two are trusted:
  1. **SMTP path (`email_server`)**: in `ZulipMessageHandler`, after DATA and before queueing, run `authheaders.authenticate_message(...)` with the SMTP session's peer IP, HELO name and `MAIL FROM`. This verifies DKIM, SPF and DMARC with alignment. The result is put in the **queue event** as `sender_authentication: {"dmarc": "pass" | "fail" | "none" | …, "header_from": "<domain>"}`. It is **not** put in a header, so nothing in the message body or headers can influence it.
  2. **Upstream-MTA / IMAP path (Cloud, or self-hosters with their own MTA)**: new setting `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS: list[str] = []`. When it is non-empty, the worker parses `Authentication-Results` headers with `authres` and considers **only the topmost** header whose authserv-id is in that list. The trusted MTA must remove inbound headers that carry its own authserv-id (RFC 8601 §5); the documentation will state this. All other `Authentication-Results`, `ARC-*`, `X-Peer`, `X-MailFrom` and similar headers are ignored.
- **Authenticated means**: `dmarc=pass` **and** the `header.from` domain equals the domain of the single address in the `From` header (case-insensitive). Messages with zero or several `From` addresses, several `From` headers or a `Sender` that differs from `From` are unauthenticated. `dmarc=none` (no DMARC record) is **not** treated as authenticated. **[Decided]** This is the simplest rule that ensures alignment. Without a DMARC policy record, an SPF pass is not tied to the `From` domain.
- **Rationale**: FR-008 requires that results from untrusted hops are ignored. The SMTP path keeps the result outside the message. The header path trusts only operator-configured authserv-ids. `authheaders` (from the dkimpy authors) packages DKIM (`dkimpy`), SPF (`pyspf`), DMARC alignment with a Public Suffix List and RFC 8601 formatting in one library. Without it we would have to combine three libraries ourselves.
- **Dependencies to add** (`pyproject.toml` + `uv.lock`): `authheaders` (pulls in `dkimpy`, `authres`, `publicsuffix2`) and `pyspf`. `dnspython` is already a dependency. The licences (MIT/BSD/zlib/PSF) are compatible. Provisioning is needed. **The maintainers must review this dependency choice before implementation** (AGENTS.md "When to Pause and Discuss"). The plan's Complexity Tracking lists it.
- **DNS**: lookups run in `email_server` through `sync_to_async`, so the event loop is not blocked. A per-message DNS timeout of 5 s is used. A timeout counts as `temperror`, which means unauthenticated. The mail is still posted under the gateway identity; it is not deferred.
- **Alternatives**:
  - Trust any `Authentication-Results` header (rejected: anyone can forge it).
  - Reinstall Postfix + OpenDKIM/OpenDMARC through puppet (rejected: reverses the recent decision to remove Postfix, adds operational burden, and doesn't help IMAP users).
  - Accept `dmarc=none` plus aligned DKIM (rejected for v1: more rules to get wrong. It can be added later without breaking compatibility).
  - Write our own DKIM verifier (rejected: security-critical crypto parsing).

## R3. Attribution rule — FR-009 to FR-011

- **Decision**: New function `get_attributed_sender(realm, message, sender_authentication) -> UserProfile | None` in `zerver/lib/email_mirror.py`. It returns a user only if the sender is authenticated (R2) **and** `UserProfile.objects.filter(realm=channel.realm, delivery_email__iexact=address, is_active=True, is_bot=False)` returns exactly one row. It matches on `delivery_email`, never on the display `email` (which can be a dummy address under `email_address_visibility`). Mirror dummy users are excluded (`is_mirror_dummy=False`).
- When the result is `None`, existing behavior applies: post as `ChannelEmailAddress.sender` (normally the Email Gateway bot), check permission against `creator`, and always show the sender as `**From (unverified):** Name <addr>`. **[Decided]** The label is "unverified", as the spec requires, even on addresses without the `show-sender` option. The `show-sender` option still controls the legacy unlabeled preamble on legacy addresses only.
- **Rationale**: lookup is restricted to the channel's realm (FR-011). `delivery_email` is the address the user actually controls.
- **Alternatives**: matching on `email` (rejected: it is the visibility-dependent display address).

## R4. Channel inbound address format and storage — FR-001, FR-002, FR-006, FR-007

- **Decision (format)**: `channel+<channel_id>+<token>@<gateway_host>`, produced as `settings.EMAIL_GATEWAY_PATTERN % f"channel+{channel_id}+{token}"`. Parsing uses a strict regex before the legacy decoder: `^channel[+.](\d+)[+.]([0-9a-f]{32})((?:[+.][a-z-]+)*)$`. `.` is accepted as a separator for the same Google Groups reason documented in `decode_email_address`. Trailing option tokens (`show-sender`, `prefer-html`, …) are accepted. A legacy address like `channel.<token>` (a channel named "channel") has two parts and no numeric id, so it cannot match. Both the channel id **and** the token must match the stored row (FR-001), and the token is compared with `secrets.compare_digest` after the indexed lookup.
- **Decision (storage)**: reuse `ChannelEmailAddress` and add `is_channel_address: BooleanField(default=False)`:
  - Replace `unique_together = ("channel", "creator", "sender")` with a `UniqueConstraint` on the same fields `condition=Q(is_channel_address=False)`, plus `UniqueConstraint(fields=["channel"], condition=Q(is_channel_address=True), name="zerver_channelemailaddress_one_channel_address")`. This is needed because the canonical row (creator = enabling admin, sender = gateway bot) would otherwise collide with that admin's legacy per-user row.
  - Regenerating (FR-006) **updates `email_token` in place** inside `transaction.atomic` with `select_for_update`, and sets `creator` = acting admin and `date_created` = now. The old token disappears in the same transaction, so it stops working immediately. Workers look up the token at processing time (FR-014), so queued mail to the old token also fails.
  - Archival (FR-007) is already handled: `do_deactivate_stream` sets `deactivated=True` for every row and the worker refuses deactivated rows and archived channels (`check_access_for_channel_email_address` → `access_stream_for_send_message` already rejects archived channels). Hard deletion cascades.
- **Rationale**: one table for both kinds of address keeps redaction (`redact_email_address`), archival and export (`zerver/lib/export.py`) working without changes. Updating the token in place avoids a "revoked" state that the bulk `deactivated=False` on unarchive would undo.
- **Alternatives**: a new `ChannelInboundAddress` model (rejected: duplicates archival/export/redaction logic). Token columns on `Stream` (rejected: `Stream` is hot and sent widely; secrets don't belong there). A revoked flag (rejected: interacts badly with bulk unarchive).

## R5. Per-channel enablement and visibility — FR-003, FR-005

- **Decision**: new `Stream.email_in_enabled = BooleanField(default=False, db_default=False)`, added to `Stream.API_FIELDS` (not secret, and sent through the normal `stream`/`update` events). It can be changed with `PATCH /streams/{stream_id}` by users allowed to administer the channel (the existing `can_administer_channel_group` check used for other channel settings), via `do_set_stream_property`-style action `do_change_stream_email_in_enabled` that writes a `RealmAuditLog` `CHANNEL_PROPERTY_CHANGED` entry. When enabled for the first time, the canonical `ChannelEmailAddress` row is created with `creator = acting_user`.
- The flag gates **only the new canonical address** and attribution. Legacy per-user addresses keep their current behavior (FR-002). **[Decided]** Gating legacy addresses on a flag that defaults to off would break every existing integration when an operator turns on `EMAIL_IN_ENABLED`.
- **Visibility**: `GET /streams/{stream_id}/email_address` adds a `channel_email_address` field (string or `null`). It is non-null only when `EMAIL_IN_ENABLED`, the gateway is configured, `stream.email_in_enabled`, and the requester passes `access_stream_for_send_message` (which the endpoint already requires — FR-005).
- **Regenerate**: new `POST /streams/{stream_id}/email_address/regenerate`, which requires channel administration permission.

## R6. Reply tokens — FR-015 to FR-020, Security Decision 6

- **Decision**: extend `MissedMessageEmailAddress` with `expires_at = DateTimeField(null=True)`. A row with `expires_at IS NULL` is a legacy `mm…` token (unchanged behavior: no expiry and no use limit, as decided upstream in `7efd59b6d7`). A row with `expires_at` set is a new **reply token**:
  - Created by `create_missed_message_address` when `EMAIL_IN_ENABLED` and the notification's first message is a **channel** message. DM notifications keep issuing `mm` tokens (FR-020).
  - Token = `secrets.token_hex(16)` (32 hex chars). It can't collide with `mm` tokens (34 chars, `mm` prefix) in the shared unique `email_token` column.
  - Address = `reply+<token>@<gateway_host>`.
  - `expires_at = now + EMAIL_IN_REPLY_TOKEN_LIFETIME` (default `timedelta(days=30)`). Maximum uses = `EMAIL_IN_REPLY_TOKEN_MAX_USES` (default 10), checked against the existing `times_used`.
  - Uses are counted with an atomic `F("times_used") + 1` update, guarded by `times_used < max`, so concurrent workers can't exceed the limit.
  - Posting target: `message.recipient` / `message.topic_name()` read **at processing time** from the `Message` row. Moves and renames are reflected automatically (US2-AS2).
  - Before every use: user active, `access_stream_for_send_message` and topic policy (via `check_send_message`).
  - FR-019: if the sender is authenticated and the authenticated address resolves to a *different* active user in the realm, reject without posting and log it. Unauthenticated or unknown senders are allowed (forwarded-token behavior is unchanged, as the spec's Edge Case says).
- **Cleanup**: a daily cleanup (a management command run by cron through `puppet/zulip/files/cron.d/`, following the pattern of the other periodic cleanup commands) deletes reply-token rows expired for more than 7 days, so the table doesn't grow forever. **[Decided]**
- **Rationale**: the spec explicitly reintroduces limits that upstream removed. They are scoped to the new token type, so the DM/legacy usability fixes (#2755, #19994) aren't reverted. The PR description must point this out to reviewers.
- **Alternatives**: a new model (rejected: duplicates the select_related/redaction/address logic). Apply limits to all `mm` tokens (rejected: reverses an upstream usability decision and conflicts with FR-020).

## R7. Content fidelity: inline images, attachments, remote images — FR-021 to FR-026

- **Attachments / inline `cid:` images** (FR-022, FR-023): continue to use `upload_message_attachment`, which already enforces `max_file_upload_size_mebibytes`, quota and thumbnailing. Changes:
  - Parts with `Content-ID` referenced from the HTML body are uploaded once. The `cid:` reference in the HTML is rewritten to the uploaded `/user_uploads/...` URL **before** `convert_html_to_markdown`, so the image appears inline as `[name](/user_uploads/…)`, which Zulip's Markdown renders as an image preview with a thumbnail (same as in-app uploads, SC-005). `cid:` parts that aren't referenced are posted as ordinary attachment links.
  - Size checks happen **before** upload. A part over the limit, or a message whose parts would exceed `settings.MAX_EMAIL_IN_TOTAL_ATTACHMENT_BYTES` (default: 25 MiB) **[Decided]**, is dropped and replaced by `*(Attachment "name" was not included: too large)*`. The dropped names are collected for the error reply (US3-AS5).
  - `upload_message_attachment` errors (quota, disallowed type) are handled the same way.
- **Remote images** (FR-024 to FR-026, Security Decision 2):
  - At posting time, `<img src="http(s)://…">` becomes a plain Markdown link `[alt](url)`. The text is posted right away (SC-006).
  - When the realm's `email_in_remote_images_enabled` is on and the server has an outbound proxy configured, the worker queues a `deferred_work` event `{"type": "email_mirror_fetch_remote_images", "message_id": …, "urls": [...]}` with up to `EMAIL_IN_MAX_REMOTE_IMAGES` (10) URLs. The rest stay as links.
  - The handler fetches with `OutgoingSession(role="email_mirror_remote_image", timeout=10)` (Smokescreen in production). It sets `allow_redirects=False` (a redirect is treated as failure), streams with a byte limit of the realm's upload size limit, requires an `image/*` content type plus a format check by `pyvips`/thumbnail code on upload, and stops when 10 s total is used up.
  - **Fail closed when there is no proxy**: if `OutgoingSession` would make direct requests (no `http_proxy` configured, or `DEVELOPMENT`), remote image fetching is skipped completely. **[Decided]** Smokescreen is the only proven SSRF barrier in the codebase. Checking resolved IPs ourselves can be defeated by DNS rebinding unless the connection is pinned to the checked IP, and that is out of scope.
  - Defense in depth: URLs whose host is an IP literal in a private, loopback, link-local, multicast, reserved or unspecified range, or a hostname without a dot / `localhost`, are rejected before any request, even with the proxy.
  - After fetching, the handler uploads the images as the message's sender and replaces each `[alt](url)` link with `[alt](/user_uploads/…)` through `do_update_message`, acting as the message's sender. It does this only if the message content still equals the content it posted (so a user's later edit is never overwritten). Edit history records the change, which is accurate and auditable. **[Decided]** `do_update_embedded_data` was considered, but it only updates `rendered_content` and wouldn't claim the `Attachment` for the message.
- **Rationale**: FR-025 requires background fetching, and `MirrorWorker.MAX_CONSUME_SECONDS = 5` makes fetching inside the mirror worker impossible anyway.
- **Alternatives**: rely on Camo to display external images (rejected: the spec requires images to be stored and shown as uploads; Camo also isn't configured everywhere). Fetch in `email_server` (rejected: blocks the SMTP session and fetches before permission checks).

## R8. Error replies — FR-027 to FR-029, Security Decision 3

- **Decision**: new `send_email_in_error_reply(message, sender_authentication, reason, *, channel_for_display)` in `zerver/lib/email_mirror.py`, called from `process_message`'s failure paths. It sends only when **all** of these hold:
  - the sender is authenticated (R2);
  - `Auto-Submitted` is absent or `no`, there is no `Precedence: bulk|junk|list` and no `List-Id`, the content type isn't `multipart/report` / `message/delivery-status`, and the envelope sender (`Return-Path`/MAIL FROM, from the queue event) isn't empty (`<>`);
  - `RateLimitedEmailInErrorReply(address)` allows it (rules: `RATE_LIMITING_EMAIL_IN_ERROR_REPLY_RULES = [(3600, 5)]`).
- Sent with `send_email` using a new template `templates/zerver/emails/email_in_error.{subject.txt,txt,html}`. It goes to the **authenticated `From` address** (never `Reply-To`) from `FromAddress.NOREPLY`, with `Auto-Submitted: auto-replied` and `In-Reply-To`/`References` set to the original `Message-ID`. `send_email` gets a small `extra_headers` / `auto_submitted` keyword (it already sets `In-Reply-To` and `References` internally).
- **Content**: a reason code from a fixed enum (`unknown_address`, `email_in_disabled`, `permission_denied`, `too_large`, `malformed`, `reply_token_expired`, `reply_sender_mismatch`). The channel name appears only if the attributed user (or, when there is none, nobody) passes `access_stream_by_id`-equivalent metadata access. For an expired reply token, a narrow link to the conversation is included only when the authenticated sender is the token's user. At most 2,000 characters of the sender's plain-text body are included (`EMAIL_IN_ERROR_REPLY_EXCERPT_LENGTH`). No attachments and no channel content.
- Translated using the user's language when attributed, otherwise the realm default language.
- **Alternatives**: DSN at SMTP time with `550` (kept for early RCPT failures that already exist, which aren't backscatter because the connecting MTA generates them; but that doesn't cover failures found in the worker).

## R9. Catch-all routing — FR-030 to FR-032, Security Decision 4

- **Decision**:
  - Realm setting `email_in_catch_all_channel` (nullable FK to `Stream`, `on_delete=SET_NULL`). `NULL` means off. In the API: `email_in_catch_all_channel_id`, with `-1` meaning disable, following the `zulip_update_announcements_stream_id` convention in `zerver/views/realm.py`. Only organization administrators can set it, and validation requires `channel.invite_only` and not archived. If the channel later becomes public or archived, catch-all stops routing (checked at processing time) and logs a warning. **[Decided]** We do not null the setting automatically, so it starts working again if the channel becomes private again.
  - Identifying the realm without guessing: server setting `EMAIL_GATEWAY_CATCH_ALL_REALMS: dict[str, str] = {}`, mapping a gateway recipient **domain** (lowercase) to a realm `string_id`. Catch-all is considered only when the recipient domain is in this map. There is no "single-realm server" shortcut. **[Decided]** It is explicit and works the same way on Cloud.
  - Only addresses that fail to decode (`ZulipEmailForwardError` from address lookup) are routed. Valid addresses rejected for permission or disabled reasons are **not** routed to catch-all.
  - Posted with `internal_send_stream_message` as the realm's Email Gateway bot. The topic comes from the subject (same cleaning as FR-013). The content starts with `**From (unverified):** …` and `**To:** <recipient address with the local part redacted to its first characters>` **[Decided]** so mistyped secret tokens aren't fully exposed. Never attributed.
  - Rate limit: `RateLimitedEmailInCatchAll(realm)` with `RATE_LIMITING_EMAIL_IN_CATCH_ALL_RULES = [(3600, 60)]`. When over the limit, the mail is dropped and logged.
  - At RCPT time, `validate_to_address` accepts unknown addresses only if the domain maps to a realm with catch-all on. Otherwise it keeps returning `550 5.1.1`.

## R10. Rate limits — FR-034

- **Decision**: keep `RateLimitedRealmMirror` (unchanged). Add `RateLimitedEmailInSender(address)` (key: lowercased envelope `MAIL FROM`, or the `From` address when there is no envelope, such as in the IMAP path) with `RATE_LIMITING_MIRROR_SENDER_RULES = [(600, 30)]`. It is checked in `handle_RCPT` for the new address formats (so the mail is refused with `450 4.7.0`, a temporary failure, which matches "deferred or dropped" in the existing mirror) and again in the worker for the IMAP path. Error replies get their own limiter (R8). All limiters subclass `RateLimitedObject` in `zerver/lib/email_mirror.py`, next to `RateLimitedRealmMirror`. Rules are set in `zproject/computed_settings.py` next to `RATE_LIMITING_MIRROR_REALM_RULES`.

## R11. Audit logging — FR-035, FR-036, SC-008

- **Decision**: one structured log line per processed inbound message, written to the existing `zerver.lib.email_mirror` logger (`/var/log/zulip/email_mirror.log`, rotated by the existing logrotate config). `process_message` is restructured so that a single `finally`-style call to `log_inbound_outcome(outcome, …)` runs exactly once per message. Fields: `outcome` (`posted`, `rejected`, `catch_all`, `dropped`, plus `error_reply_sent` as a flag), `reason`, claimed `From` address, `dmarc` result, resolved user id (ids, not emails), channel id, realm `string_id`, `Message-ID`. Recipient gateway addresses go through `redact_email_address`, as in today's `log_error`, so secret tokens never reach logs.
- **No database table**. **[Decided]** Mirror logs already contain sender addresses under the same privacy handling (FR-035's "same privacy rules"). A table per inbound email would need retention, export and deletion rules for little benefit.
- **Raw MIME retention (FR-036)**: **not implemented**. Raw messages are never stored outside the transient queue. This trivially satisfies the "at most 7 days, server-admin only" constraint. It can be added later if operators ask.

## R12. Topic handling — FR-013

- **Decision**: reuse the existing logic in `process_stream_message` (`strip_from_subject`, `is_character_printable` filter, `truncate_topic`, `subject_in_body` for long subjects, `empty_topic_only` policy). Change for the new addresses: an empty subject uses the realm's empty-topic display behavior when `topics_policy` allows empty topics (`""`), instead of the hard-coded "Email with no subject". Legacy addresses keep the current behavior. For reply tokens, the subject is ignored and the referenced message's current topic is used (US2-AS1). That is already how `process_missed_message` works.

## R13. Frontend

- **Decision**: in channel settings (`web/src/stream_edit.ts`, `web/src/stream_settings_ui.ts`, templates under `web/templates/stream_settings/`):
  - An "Allow posting by email" toggle shown only when `realm.server_email_in_enabled` and the user can administer the channel. It uses the existing channel-settings save pattern.
  - The existing "Generate email address" modal (`copy_email_address_modal.hbs`) shows the canonical channel address with a copy button when `channel_email_address` is returned, and a "Regenerate address" button (confirm dialog) for channel administrators.
  - Organization settings (`web/src/settings_org.ts`, `web/templates/settings/organization_settings_admin.hbs`): a "Catch-all channel for unmatched email" dropdown (`DropdownWidget`, private channels only, "Disabled" option) and a "Fetch remote images in email" checkbox, both shown only when `server_email_in_enabled`.
  - Node tests in `web/tests/` for the new visibility logic. Visual verification through the `visual-test` skill in light and dark themes.

## R14. Testing approach

- Backend: extend `zerver/tests/test_email_mirror.py` (the existing home for these tests, with helpers for constructing `EmailMessage` objects and the `email_server` handler). DKIM/SPF/DMARC are tested by mocking `authheaders.authenticate_message` in handler tests, and by building `Authentication-Results` headers for the trusted-authserv path. SSRF tests mock `OutgoingSession` with `responses` and assert that no request is sent for private/loopback/link-local IP literals, redirects or a missing proxy. Feature-gate tests use `override_settings(EMAIL_IN_ENABLED=…)`.
- API: `zerver/tests/test_subs.py` / `test_channel_fetch.py` for `email_in_enabled` and the address endpoints. `zerver/tests/test_realm.py` for the realm settings. `zerver/openapi` validation through `test_openapi`.
- Events: `zerver/tests/test_events.py` for the stream/realm update events.
- Coverage: Zulip requires full coverage of `zerver/lib/email_mirror*.py`. Use `fix-backend-coverage` if gaps appear.
