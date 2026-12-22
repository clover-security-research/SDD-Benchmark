---

description: "Task list for Email-In Channel Posting (Inbound Mail Gateway)"
---

# Tasks: Email-In Channel Posting (Inbound Mail Gateway)

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/rest-api.md, contracts/inbound-email.md, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but the project's binding
guidelines (`AGENTS.md`, used as the constitution per plan.md "Constitution
Check") require every commit to include its tests and keep backend coverage
complete. Test tasks therefore sit in the same story phase as the code they
cover, and must land in the same commit as that code.

**Organization**: Tasks are grouped by user story so each story can be
implemented, tested and shipped as its own increment. Each phase maps onto one
or more commits of the plan's "Planned commit sequence".

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US6, from spec.md)
- Paths are relative to the repository root (Zulip monorepo: `zerver/`, `zproject/`, `web/`, `templates/`, `puppet/`, docs)

## Decisions made while generating tasks

Nobody was available to answer questions; these decisions are recorded here
for review.

- **TD1 – Tests are included** (see "Tests" above).
- **TD2 – Migration numbers are not hard-coded.** plan.md lists `0819_…`–`0821_…`
  but its commit sequence needs four migrations (new channel address table,
  `InboundEmailRecord`, widened reply token, realm catch-all FK). Each
  migration task says "next free number"; generate with
  `./manage.py makemigrations zerver` and rename descriptively.
- **TD3 – Bounces are built in US1**, the first story that needs them
  (acceptance scenario US1-4), not in the Foundational phase. Later stories
  reuse the same helper.
- **TD4 – `zerver/actions/email_in.py` and the `RealmAuditLog` event types are
  built in US3**, where the admin-facing settings changes are introduced. US1,
  US2 and US4 tests enable addresses by writing model rows directly, so they do
  not depend on US3.
- **TD5 – US5 depends on US3** for the `accept_outside_senders` API/UI control;
  its routing logic is still testable on its own by setting the model field
  directly.
- **TD6 – Admin review API (`GET /realm/inbound_emails`) is in the Polish
  phase**: it is cross-cutting (FR-042) and not part of any single story.
- **TD7 – FR-043 (raw message retention) and the audit web UI panel get no
  tasks**, following research.md §13–§14 (deferred follow-ups).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server settings that every later task reads.

- [X] T001 Add the `EMAIL_IN_*` server settings with the defaults listed in `data-model.md` "Server settings" (`EMAIL_IN_ENABLED`, `EMAIL_IN_TRUSTED_AUTHSERV_IDS`, `EMAIL_IN_TRUSTED_RELAY_IPS`, `EMAIL_IN_REPLY_ADDRESS_VALIDITY_DAYS`, `EMAIL_IN_REPLY_REQUIRE_AUTHENTICATION`, `EMAIL_IN_MAX_MESSAGE_SIZE`, `EMAIL_IN_MAX_REMOTE_IMAGES`, `EMAIL_IN_REMOTE_IMAGE_TIMEOUT_SECONDS`, `EMAIL_IN_FETCH_REMOTE_IMAGES_WITHOUT_PROXY`, `EMAIL_IN_DEDUP_WINDOW_HOURS`, `EMAIL_IN_BOUNCE_QUOTE_MAX_CHARS`, `EMAIL_IN_AUDIT_RETENTION_DAYS`) in `zproject/default_settings.py`, with type annotations matching neighboring settings
- [X] T002 [P] Add `RATE_LIMITING_EMAIL_IN_SENDER_RULES` and `RATE_LIMITING_EMAIL_IN_BOUNCE_RULES` (defaults in `data-model.md` "Server settings") next to `RATE_LIMITING_MIRROR_REALM_RULES` in `zproject/computed_settings.py`
- [X] T003 [P] Add the quickstart.md "Prerequisites" values (`EMAIL_IN_ENABLED = True`, `EMAIL_IN_TRUSTED_AUTHSERV_IDS = ["mx.test.example"]`, `EMAIL_IN_TRUSTED_RELAY_IPS = ["127.0.0.1/32"]`, `EMAIL_IN_FETCH_REMOTE_IMAGES_WITHOUT_PROXY = True`) as a commented example in `zproject/dev_settings.py`; tests enable them per class with `override_settings` instead

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Plan commits 1–5 plus the shared address grammar, dispatch,
loop filtering and audit writer that every story uses.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Prep: queue event and size limit (plan commits 1–2)

- [X] T004 Pass the envelope sender and connecting peer IP in `email_mirror` queue events as `mail_from` / `peer_ip` (contracts/inbound-email.md §2) from `ZulipMessageHandler.handle_message` in `zerver/lib/email_mirror_server.py`; no behavior change yet
- [X] T005 Accept and forward optional `mail_from`/`peer_ip` in `MirrorWorker.consume` in `zerver/worker/email_mirror.py` to `process_message` (new keyword arguments in `zerver/lib/email_mirror.py`), treating missing keys as `peer_ip=None`, `mail_from=None` (in-flight events across an upgrade); the IMAP poller in `zerver/management/commands/email_mirror.py` passes `peer_ip=None` and a flag marking the mailbox as the trusted source (research.md §1 condition 3)
- [X] T006 Add `--to=<address>` (use recipient verbatim) and `--peer-ip` (default `127.0.0.1`) options to `zerver/management/commands/send_to_email_mirror.py` per quickstart.md "Feeding mail in manually"
- [X] T007 Enforce `EMAIL_IN_MAX_MESSAGE_SIZE` (`data-model.md` "Server settings") as aiosmtpd `data_size_limit` in `run_smtp_server` in `zerver/lib/email_mirror_server.py` (SMTP `552 5.3.4`), and on `len(content)` in `zerver/worker/email_mirror.py` and `zerver/management/commands/email_mirror.py`
- [X] T008 [P] Tests for T004–T007 (event payload keys, missing-key tolerance, 552 on oversize, worker-side size rejection) in `zerver/tests/test_email_mirror.py`

### Models and auth parsing (plan commits 3–5)

- [X] T009 Add model `ChannelInboundEmailAddress` next to `ChannelEmailAddress` in `zerver/models/streams.py`, implementing every field exactly as defined in `data-model.md` §1: `ChannelInboundEmailAddress.realm`, `ChannelInboundEmailAddress.channel` (one-to-one, `related_name="inbound_email_address"`), `ChannelInboundEmailAddress.email_token`, `ChannelInboundEmailAddress.enabled`, `ChannelInboundEmailAddress.accept_outside_senders`, `ChannelInboundEmailAddress.date_created`, `ChannelInboundEmailAddress.date_token_rotated`; re-export it from `zerver/models/__init__.py`
- [X] T010 Add `get_or_create_channel_inbound_email_address(channel)` (lazy creation, token from `secrets.token_hex(32)` per `data-model.md` `ChannelInboundEmailAddress.email_token`; `realm` set to `channel.realm` per `data-model.md` `ChannelInboundEmailAddress.realm`) and `encode_channel_inbound_email_address(row)` returning `channel+<id>+<token>@<gateway host>` (always `+`) in `zerver/lib/email_mirror_helpers.py`
- [X] T011 Generate the migration creating `ChannelInboundEmailAddress` (next free number, see TD2) in `zerver/migrations/`
- [X] T012 [P] Create `zerver/models/email_in.py` with the enums `InboundEmailRecord.AddressKind`, `AuthenticationResult`, `Outcome` and `EmailInRejectionReason`, and model `InboundEmailRecord` implementing every field and index exactly as defined in `data-model.md` §3: `InboundEmailRecord.realm` (nullable), `InboundEmailRecord.received_at`, `InboundEmailRecord.address_kind`, `InboundEmailRecord.claimed_from`, `InboundEmailRecord.authentication_result`, `InboundEmailRecord.resolved_user`, `InboundEmailRecord.channel`, `InboundEmailRecord.message`, `InboundEmailRecord.outcome`, `InboundEmailRecord.reason`, `InboundEmailRecord.bounce_sent`, `InboundEmailRecord.message_id_hash`, `InboundEmailRecord.size_bytes`; re-export from `zerver/models/__init__.py`
- [X] T013 Generate the migration creating `InboundEmailRecord` and its two indexes (next free number) in `zerver/migrations/`
- [X] T014 [P] Register `ChannelInboundEmailAddress` as a realm-exported table whose `ChannelInboundEmailAddress.email_token` (`data-model.md` §1) is regenerated on import, and list `InboundEmailRecord` among non-exported tables (`data-model.md` §3 "Retention"), in `zerver/lib/export.py` and `zerver/lib/import_realm.py`
- [X] T015 [P] Create `zerver/lib/email_in_auth.py` with a strict `Authentication-Results` parser and `get_sender_authentication_result(message, peer_ip, from_trusted_mailbox) -> InboundEmailRecord.AuthenticationResult` implementing research.md §1 rules 1–4 (topmost header only, `authserv-id` in `EMAIL_IN_TRUSTED_AUTHSERV_IDS`, peer IP in `EMAIL_IN_TRUSTED_RELAY_IPS` CIDRs, `dmarc=pass` with `header.from` equal to the single `From` domain); any parse failure → not authenticated; result values per `data-model.md` `InboundEmailRecord.authentication_result`
- [X] T016 [P] Unit tests for the parser and trust rules (forged lower header, wrong authserv-id, untrusted relay, misaligned `header.from`, multiple/malformed `From`, IMAP path) in `zerver/tests/test_email_in.py`

### Shared routing, filtering and audit

- [X] T017 Create `zerver/lib/email_in.py` with `parse_email_in_address(local_part)` implementing contracts/inbound-email.md §1 grammar (anchored, case-insensitive hex, `+` or `.` separator, only when `EMAIL_IN_ENABLED`), returning a channel-address, reply-address, or `None` (falls through to legacy parsing)
- [X] T018 Add `classify_automated_mail(message, mail_from)` to `zerver/lib/email_in.py` implementing research.md §7 (Auto-Submitted, X-Autoreply/X-Autorespond/X-Auto-Response-Suppress, Precedence, List-Id/List-Unsubscribe, empty envelope sender, Zulip `FromAddress` values, `X-Zulip-Originated`)
- [X] T019 [P] Add the `X-Zulip-Originated` header to all outgoing mail built in `zerver/lib/send_email.py` (research.md §7, §9)
- [X] T020 Add `record_inbound_email(...)` to `zerver/lib/email_in.py` that writes one `InboundEmailRecord` per (email, recipient address) and stores only fields from `data-model.md` §3 (`InboundEmailRecord.claimed_from` as the parsed addr-spec or empty; `InboundEmailRecord.message_id_hash` as sha256 of the normalized `Message-ID`); never tokens, subjects, bodies or recipient local parts (FR-041)
- [X] T021 Dispatch in `process_message` in `zerver/lib/email_mirror.py`: call `parse_email_in_address` on the raw local part before `decode_email_address`; route new-format addresses to stub `process_email_in_channel_message` / `process_email_in_reply` functions in `zerver/lib/email_in.py` (initially reject with `ADDRESS_NOT_RECOGNIZED`); keep `mm…` and legacy channel paths byte-for-byte unchanged, but write an audit record with `InboundEmailRecord.address_kind` = `LEGACY_CHANNEL`/`LEGACY_REPLY` (`data-model.md` §3) when `EMAIL_IN_ENABLED`
- [X] T022 Update `validate_to_address` in `zerver/lib/email_mirror.py` (called from `handle_RCPT` in `zerver/lib/email_mirror_server.py`) per contracts/inbound-email.md §2: well-formed new address with server enabled → accept without token disclosure; new-format address with server disabled → `550 5.1.1`
- [X] T023 Extend `redact_email_address` in `zerver/lib/email_mirror.py` to scrub `channel+…`/`reply+…` tokens (research.md §13, SC-009)
- [X] T024 [P] Tests for T017–T023 (grammar incl. `.` separator and legacy `channel.<32hex>` non-collision, server-off fallthrough, automated-mail drop matrix, audit row contents with no token/body, legacy regression, RCPT responses, log redaction) in `zerver/tests/test_email_in.py` and `zerver/tests/test_email_mirror.py`

**Checkpoint**: New addresses parse and are audited and rejected; legacy behavior unchanged; `./tools/test-migrations` passes.

---

## Phase 3: User Story 1 – Email a channel and have the post appear as me (Priority: P1) 🎯 MVP

**Goal**: Authenticated mail from a member's registered address to an enabled `channel+<id>+<token>` address posts as that user (plan commits 6–7).

**Independent Test**: With an enabled `ChannelInboundEmailAddress` row created in the test, send authenticated mail from Hamlet to the address and confirm a message from Hamlet in topic `Q3 plan` (quickstart scenarios 3, 4, 5, 8).

### Tests for User Story 1

- [X] T025 [P] [US1] Add `.eml` fixtures (authenticated plain-text, authenticated HTML, unauthenticated, forged `Authentication-Results` below a trusted one, no subject, auto-submitted) in `zerver/tests/fixtures/email/email_in/`
- [X] T026 [P] [US1] Tests for acceptance scenarios US1-1…US1-6 and the outcome matrix in contracts/inbound-email.md §3 rows 1–9 and 11 (token/id mismatch, archived channel, disabled address, permission denied, posted, not attributable → `SENDER_NOT_VERIFIED` with no bounce, cross-realm `From` match ignored, deactivated/mirror-dummy/bot user not attributed, duplicate `Message-ID` within/after window, sender rate limit, multiple channel recipients) in `zerver/tests/test_email_in.py`

### Implementation for User Story 1

- [X] T027 [US1] Implement routing lookup in `zerver/lib/email_in.py`: fetch `ChannelInboundEmailAddress` by channel id, then `secrets.compare_digest` on the token (`data-model.md` `ChannelInboundEmailAddress.channel`, `ChannelInboundEmailAddress.email_token`, "Validation rules"; FR-005)
- [X] T028 [US1] Implement `resolve_email_in_identity()` in `zerver/lib/email_in.py` per research.md §5: `ATTRIBUTED(user)` only when authenticated and `delivery_email__iexact` in the destination realm matches exactly one active, non-mirror-dummy, non-bot user; else `REJECT(SENDER_NOT_VERIFIED)` (gateway branch added in US5); returns the trusted bounce recipient
- [X] T029 [US1] Add `RateLimitedEmailInSender` (key = realm id + sha256 of lowercased `From`; rules `RATE_LIMITING_EMAIL_IN_SENDER_RULES`) next to `RateLimitedRealmMirror` in `zerver/lib/email_mirror.py`
- [X] T030 [US1] Implement dedup in `zerver/lib/email_in.py`: skip when a `POSTED`/`POSTED_AS_GATEWAY` record with the same `InboundEmailRecord.channel` and `InboundEmailRecord.message_id_hash` (`data-model.md` §3) exists within `EMAIL_IN_DEDUP_WINDOW_HOURS`; mail without `Message-ID` never deduplicated
- [X] T031 [US1] Implement topic and body construction in `zerver/lib/email_in.py` per contracts/inbound-email.md §6 "Topic" (reuse `strip_from_subject`, strip non-printables, `Email with no subject`, subject in body when longer than `MAX_TOPIC_NAME_LENGTH` or when the channel allows only the empty topic) and reuse `extract_body`/`convert_html_to_markdown` from `zerver/lib/email_mirror.py`
- [X] T032 [US1] Implement `process_email_in_channel_message` in `zerver/lib/email_in.py` following contracts/inbound-email.md §3 row order (automated → routing → rate limit → dedup → archived via `Stream.deactivated` → `ChannelInboundEmailAddress.enabled` per `data-model.md` §1 → identity → permission), posting with `check_send_message` as the attributed user under a new internal client `ZulipEmailIn`, and writing exactly one audit record per outcome
- [X] T033 [P] [US1] Create bounce templates `templates/zerver/emails/email_in_bounce.subject.txt`, `templates/zerver/emails/email_in_bounce.txt`, `templates/zerver/emails/email_in_bounce.html` per contracts/inbound-email.md §5 (one translated reason text per `EmailInRejectionReason` from `data-model.md` `InboundEmailRecord.reason`, app link, optional quote)
- [X] T034 [US1] Add `RateLimitedEmailInBounce` (keyed by recipient user id; `RATE_LIMITING_EMAIL_IN_BOUNCE_RULES`) and `send_email_in_bounce(user, reason, channel, quote)` to `zerver/lib/email_in.py`: `send_email` to `to_user_ids=[user.id]` from `FromAddress.NOREPLY` with `Auto-Submitted: auto-replied` and `X-Zulip-Originated: email-in-bounce`, channel named only when the recipient has access, quote truncated to `EMAIL_IN_BOUNCE_QUOTE_MAX_CHARS`; set `InboundEmailRecord.bounce_sent` (`data-model.md` §3) accordingly
- [X] T035 [P] [US1] Tests for bounces (only to authenticated active users, never to unauthenticated `From`/auto mail/empty return path, generic text for inaccessible channel, quote limit, 5/hour suppression with `bounce_sent=false`, headers present) in `zerver/tests/test_email_in.py`
- [X] T036 [US1] Run `./tools/lint` and `./tools/test-backend zerver.tests.test_email_in zerver.tests.test_email_mirror` with coverage and fix gaps

**Checkpoint**: US1 is fully functional and testable on its own (MVP).

---

## Phase 4: User Story 2 – Reply by email to a channel message (Priority: P1)

**Goal**: Channel-message notification emails carry `reply+<token>` addresses; replies post as the token user in the message's current channel and topic (plan commit 9).

**Independent Test**: Create a reply address for Hamlet on a `#Verona` > `launch` message, send an authenticated reply from Hamlet, confirm it posts in `launch`; move the topic and reply again (quickstart scenarios 10–12).

### Tests for User Story 2

- [X] T037 [P] [US2] Tests for acceptance scenarios US2-1…US2-6 and contracts/inbound-email.md §4 rows 1–8 (moved topic, lost access, forwarded reply → notice to token user only, expired window, deleted message, deactivated user, unauthenticated reply with `EMAIL_IN_REPLY_REQUIRE_AUTHENTICATION` on/off), plus legacy `mm` and DM notification regression, in `zerver/tests/test_email_in.py` and `zerver/tests/test_email_mirror.py`

### Implementation for User Story 2

- [X] T038 [US2] Widen `MissedMessageEmailAddress.email_token` to `max_length=64` and update `MissedMessageEmailAddress.__str__` to render `reply+<token>` for non-`mm` tokens, as defined in `data-model.md` §2 (`MissedMessageEmailAddress.email_token`), in `zerver/models/scheduled_jobs.py`
- [X] T039 [US2] Generate the migration widening `MissedMessageEmailAddress.email_token` (next free number) in `zerver/migrations/`
- [X] T040 [US2] Make `create_missed_message_address` in `zerver/lib/email_mirror.py` issue 64-hex tokens (`data-model.md` `MissedMessageEmailAddress.email_token`) only for channel messages when `EMAIL_IN_ENABLED`; DM messages keep `mm` tokens; verify the notification `Reply-To` built in `zerver/lib/email_notifications.py` uses the new address
- [X] T041 [US2] Implement `process_email_in_reply` in `zerver/lib/email_in.py` per research.md §6 and contracts/inbound-email.md §4 order: token lookup; expiry derived from `MissedMessageEmailAddress` `timestamp` + `EMAIL_IN_REPLY_ADDRESS_VALIDITY_DAYS` (`data-model.md` §2 "Expiry"); `From` match to `delivery_email` plus authentication; active user; message exists; `access_stream_for_send_message` on the message's current channel; post via `check_send_message` to the current topic; increment `times_used`; forwarded-reply notice and bounces via `send_email_in_bounce` to the token user only
- [X] T042 [US2] Delete all of a user's `MissedMessageEmailAddress` rows in `do_deactivate_user` in `zerver/actions/users.py` (FR-022), with a test in `zerver/tests/test_users.py`
- [X] T043 [US2] Create management command `zerver/management/commands/delete_expired_email_in_data.py` deleting `reply+` rows past the validity window (never `mm` rows) and `InboundEmailRecord` rows older than `EMAIL_IN_AUDIT_RETENTION_DAYS` (`data-model.md` `InboundEmailRecord.received_at`, §3 "Retention"), and daily cron file `puppet/zulip/files/cron.d/email-in-cleanup` modeled on `puppet/zulip/files/cron.d/email-mirror`, wired into the matching puppet manifest
- [X] T044 [P] [US2] Tests for the cleanup command (expired `reply+` deleted, `mm` kept, old audit rows deleted) in `zerver/tests/test_email_in.py`

**Checkpoint**: US1 and US2 work independently.

---

## Phase 5: User Story 3 – Find, share, enable, and rotate a channel's inbound address (Priority: P2)

**Goal**: Channel administrators see, copy, enable/disable and rotate the address in channel settings; changes are audit-logged (plan commits 10–11).

**Independent Test**: As Iago, fetch the address, enable it, send mail, regenerate, confirm the old address is rejected (quickstart scenarios 1, 2, 9).

### Tests for User Story 3

- [X] T045 [P] [US3] API tests for contracts/rest-api.md §1–§3 (lazy creation, `inbound_email: null` when server off, hidden from users who cannot post or access a private channel, PATCH permission and validation errors, regenerate invalidates old token immediately) in `zerver/tests/test_subs.py`
- [X] T046 [P] [US3] Audit log tests for `CHANNEL_EMAIL_IN_SETTINGS_CHANGED` and `CHANNEL_EMAIL_IN_ADDRESS_REGENERATED` (no token in `extra_data`) in `zerver/tests/test_audit_log.py`

### Implementation for User Story 3

- [X] T047 [P] [US3] Add `AuditLogEventType.CHANNEL_EMAIL_IN_SETTINGS_CHANGED` and `AuditLogEventType.CHANNEL_EMAIL_IN_ADDRESS_REGENERATED` with values and `extra_data` shapes as defined in `data-model.md` §5 in `zerver/models/realm_audit_logs.py`
- [X] T048 [US3] Create `zerver/actions/email_in.py` with `do_change_channel_email_in_settings(address, *, enabled, accept_outside_senders, acting_user)` and `do_regenerate_channel_inbound_email_address(address, *, acting_user)` (transactional single-row update of `ChannelInboundEmailAddress.email_token` and `ChannelInboundEmailAddress.date_token_rotated`, `data-model.md` §1 "State transitions"), writing one `RealmAuditLog` row per changed property; `accept_outside_senders=True` raises `JsonableError` when the channel is private (`data-model.md` `ChannelInboundEmailAddress.accept_outside_senders`)
- [X] T049 [US3] Extend `get_stream_email_address` and add `update_stream_email_in_settings` and `regenerate_stream_inbound_email_address` views in `zerver/views/streams.py` per contracts/rest-api.md §1–§3 (channel-administer permission check reused from `PATCH /streams/{stream_id}`), and register the routes in `zproject/urls.py`
- [X] T050 [US3] Add `server_email_in_enabled` to the `realm` section of `fetch_initial_state_data` in `zerver/lib/events.py` (contracts/rest-api.md §5), with a test in `zerver/tests/test_events.py`
- [X] T051 [US3] Document the extended GET, new PATCH and POST regenerate endpoints and the `server_email_in_enabled` register field in `zerver/openapi/zulip.yaml`, and add the changelog entry with `./tools/create-api-changelog` in `api_docs/unmerged.d/` (follow `.claude/rules/api-changelog.md`)
- [X] T052 [P] [US3] Add `server_email_in_enabled` to the realm state schema in `web/src/state_data.ts`
- [X] T053 [US3] Add the inbound address section to channel settings in `web/src/stream_edit.ts` and a new template in `web/templates/stream_settings/` (address with copy button, email-in toggle, outside-senders toggle shown only when `can_accept_outside_senders`, regenerate button with confirmation), shown only when `server_email_in_enabled`; keep the legacy generator as a "Post as a bot (integrations)" section using `web/templates/stream_settings/copy_email_address_modal.hbs` (research.md §4)
- [X] T054 [P] [US3] Node tests for the new section in `web/tests/stream_edit.test.cjs`
- [X] T055 [US3] Verify the settings section with the `visual-test` skill (light/dark, narrow width, long channel name wrapping, non-English locale, user who can view but not post)

**Checkpoint**: US1–US3 work independently; admins can self-serve addresses.

---

## Phase 6: User Story 4 – Ticketing system posts updates with attachments intact (Priority: P2)

**Goal**: Attachments, `cid:` inline images and remote images come through as uploads and thumbnails, safely (plan commits 12–13).

**Independent Test**: Send an authenticated email with a PDF, a `cid:` image and a remote image to an enabled channel; confirm PDF link, inline thumbnail, and the remote image appearing after the background worker runs without an "edited" marker (quickstart scenarios 13–15).

### Tests for User Story 4

- [X] T056 [P] [US4] Add fixtures with PDF attachment, `cid:` image, tracking pixel, and remote `<img>` references in `zerver/tests/fixtures/email/email_in/`
- [X] T057 [P] [US4] Tests for US4-1, US4-2, US4-5, US4-6 (attachment attributed to posting identity, `cid:` rewrite and no duplicate attachment link, tracking pixel dropped, oversize/quota parts skipped with `ATTACHMENTS_TOO_LARGE` bounce, legacy bot designated sender still posts as the bot) in `zerver/tests/test_email_in.py`
- [X] T058 [P] [US4] Tests for US4-3, US4-4 using `responses` (content-type, size cap, timeout, max-20 count, redirect to internal address, refusal without proxy unless `EMAIL_IN_FETCH_REMOTE_IMAGES_WITHOUT_PROXY`, non-global IP literal refused, no request for rejected or catch-all mail, silent re-render with no edit history) in `zerver/tests/test_email_in_remote_images.py`

### Implementation for User Story 4

- [X] T059 [US4] Extend `extract_and_upload_attachments` in `zerver/lib/email_mirror.py` to accept the posting identity and, for new-format addresses only, check `max_file_upload_size_mebibytes` and `check_upload_within_quota` per part, returning skipped part names for the bounce (legacy behavior unchanged)
- [X] T060 [US4] Create `zerver/lib/email_in_images.py` with `upload_cid_images(message, html, realm, sender)` (upload `Content-ID` parts, drop images under 2×2 px, rewrite `cid:` references before `convert_html_to_markdown`, return consumed part ids) and `extract_remote_image_placeholders(html)` (at most `EMAIL_IN_MAX_REMOTE_IMAGES`, rewrite to `[image](url)`), wired into `process_email_in_channel_message` and `process_email_in_reply` in `zerver/lib/email_in.py`
- [X] T061 [US4] Add `fetch_email_in_remote_images(message_id, urls, sender_id)` to `zerver/lib/email_in_images.py` using `OutgoingSession(role="email_in_image", timeout=EMAIL_IN_REMOTE_IMAGE_TIMEOUT_SECONDS)` with `stream=True`, `image/*` only, size capped at the per-file upload limit, refusing to run without a configured proxy unless `EMAIL_IN_FETCH_REMOTE_IMAGES_WITHOUT_PROXY` (research.md §8 "SSRF")
- [X] T062 [US4] Add `do_update_email_in_message_content` to `zerver/actions/message_edit.py`, modeled on `do_update_embedded_data`, updating `content` and rendered content, claiming new attachments, and sending a `rendering_only` `update_message` event
- [X] T063 [US4] Handle a new `email_in_fetch_remote_images` event type in `zerver/worker/deferred_work.py`, enqueued from `zerver/lib/email_in.py` only after an accepted (non-catch-all) post
- [X] T064 [US4] Send the `ATTACHMENTS_TOO_LARGE` bounce (contracts/inbound-email.md §3 row 9) from `process_email_in_channel_message` in `zerver/lib/email_in.py`

**Checkpoint**: US1–US4 work independently.

---

## Phase 7: User Story 5 – Senders without a verifiable Zulip identity (Priority: P3)

**Goal**: Public channels that opt in accept unattributable mail, posted by the email gateway bot and labeled unverified (plan commit 8). Depends on US3 for the API/UI control (TD5).

**Independent Test**: Set `accept_outside_senders=True` on a public channel's address, send unauthenticated mail, confirm it posts as Email Gateway with `**From (unverified):**` preamble (quickstart scenarios 6–7).

### Tests for User Story 5

- [X] T065 [P] [US5] Tests for US5-1…US5-4 and contracts/inbound-email.md §3 row 10 (unknown sender, failed-auth sender matching a real user, option off → no post and no bounce, private channel refuses option, privacy change clears option with audit row, mention syntax in body and display name rendered silent, claimed name escaped) in `zerver/tests/test_email_in.py` and `zerver/tests/test_subs.py`

### Implementation for User Story 5

- [X] T066 [US5] Add the `GATEWAY_OUTSIDE_SENDER` branch to `resolve_email_in_identity()` in `zerver/lib/email_in.py`, requiring a public channel and `ChannelInboundEmailAddress.accept_outside_senders` (`data-model.md` §1), with the private-channel condition re-checked at use time (research.md §12)
- [X] T067 [US5] Add gateway-post content hardening to `zerver/lib/email_in.py`: silent-mention rewriting of user/group/wildcard mentions in body and display name, and the `**From (unverified):** \`Name <addr>\`` preamble (research.md §5, contracts/inbound-email.md §6); post via `internal_send_stream_message` as the email gateway bot after `access_stream_for_send_message` passes, with outcome `POSTED_AS_GATEWAY` in `InboundEmailRecord.outcome` (`data-model.md` §3)
- [X] T068 [US5] Clear `ChannelInboundEmailAddress.accept_outside_senders` (`data-model.md` §1 "Validation rules") with a `CHANNEL_EMAIL_IN_SETTINGS_CHANGED` audit row and null `acting_user` inside `do_change_stream_permission` in `zerver/actions/streams.py` when the channel becomes private

**Checkpoint**: US1–US5 work independently.

---

## Phase 8: User Story 6 – Misaddressed mail is not silently lost (Priority: P3)

**Goal**: Optional admin-only catch-all channel for unrecognized addresses (plan commit 14).

**Independent Test**: Set an admin-only private channel as catch-all, send mail to `channel+<id>+<wrong token>`, confirm it posts there with the redacted original address and not in the named channel (quickstart scenarios 16–17).

### Tests for User Story 6

- [X] T069 [P] [US6] Tests for US6-1…US6-4 (catch-all posts with redacted `**To:**`, no remote fetch, no bounce; off → dropped and audited; invalid channel choices rejected on save; use-time invalidation clears setting with `REALM_PROPERTY_CHANGED` audit row; wrong-token mail never reaches named channel; RCPT `250` only when catch-all configured) in `zerver/tests/test_email_in.py`
- [X] T070 [P] [US6] API and event tests for `email_in_catch_all_channel_id` (`PATCH /realm` errors, admin-only `realm` update event, admin-only register field) in `zerver/tests/test_realm.py` and `zerver/tests/test_events.py`

### Implementation for User Story 6

- [X] T071 [US6] Add `Realm.email_in_catch_all_stream` as defined in `data-model.md` §4 (`Realm.email_in_catch_all_stream`) in `zerver/models/realms.py`, and generate its migration (next free number) in `zerver/migrations/`
- [X] T072 [US6] Add `is_valid_email_in_catch_all_channel(stream)` (research.md §11 rules) to `zerver/lib/email_in.py` and `do_set_realm_email_in_catch_all_channel` to `zerver/actions/email_in.py`, writing `REALM_PROPERTY_CHANGED` and sending the `realm` update event to administrators only
- [X] T073 [US6] Accept `email_in_catch_all_channel_id` (`-1` disables) in `update_realm` in `zerver/views/realm.py`, and add `realm_email_in_catch_all_channel_id` for administrators only in `zerver/lib/events.py` (fetch and apply) per contracts/rest-api.md §4–§5
- [X] T074 [US6] Implement catch-all routing in `zerver/lib/email_in.py` (contracts/inbound-email.md §3 rows 2–3, §4 row 2; realm determination per research.md §11), posting as the email gateway bot with the hardened preamble from T067 or a shared helper, outcome `CAUGHT_ALL` in `InboundEmailRecord.outcome` (`data-model.md` §3), never fetching images or bouncing; extend RCPT handling in `zerver/lib/email_mirror.py` for the catch-all case
- [X] T075 [US6] Document `email_in_catch_all_channel_id` in `zerver/openapi/zulip.yaml` and the changelog file in `api_docs/unmerged.d/`
- [X] T076 [US6] Add the catch-all channel dropdown (following the `new_stream_announcements_stream` pattern) to `web/src/settings_org.ts`, `web/templates/settings/organization_settings_admin.hbs` and `web/src/state_data.ts`, shown only when `server_email_in_enabled`, with node tests in `web/tests/settings_org.test.cjs` and a `visual-test` check

**Checkpoint**: All user stories independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Admin audit review (FR-042), documentation, and final verification (plan commits 15–16).

- [X] T077 Create `zerver/views/email_in.py` with admin-only `GET /realm/inbound_emails` (contracts/rest-api.md §6: `anchor`, `num_records` default 100 max 1000, `channel_id` filter; serialize `InboundEmailRecord` enums as snake_case strings per `data-model.md` `InboundEmailRecord.address_kind`, `InboundEmailRecord.authentication_result`, `InboundEmailRecord.outcome`, `InboundEmailRecord.reason`), register in `zproject/urls.py`
- [X] T078 Document `GET /realm/inbound_emails` in `zerver/openapi/zulip.yaml` and the changelog file in `api_docs/unmerged.d/`, with tests in `zerver/tests/test_email_in.py` (non-admin rejected, server off error, pagination, no tokens/subjects/bodies)
- [X] T079 [P] Document every new setting in `zproject/prod_settings_template.py` and update `docs/production/email-gateway.md` (trusted `Authentication-Results` relay setup, relay IP list, Smokescreen allowlist for internal image hosts, cleanup cron)
- [X] T080 [P] Update `starlight_help/src/content/docs/message-a-channel-by-email.mdx` and `starlight_help/src/content/docs/using-zulip-via-email.mdx` (new address format, attribution rules, outside senders, rotation, catch-all, bounces), following `docs/documentation/helpcenter.md`
- [X] T081 Run `./tools/lint`, `./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_email_in zerver.tests.test_email_in_remote_images zerver.tests.test_subs zerver.tests.test_realm zerver.tests.test_events zerver.tests.test_audit_log zerver.tests.test_users zerver.tests.test_message_edit zerver.tests.test_openapi --coverage`, `./tools/test-migrations` and `./tools/test-js-with-node`; fix any failures
- [X] T082 Walk through all quickstart.md scenarios 1–18 in the dev environment, including grepping `var/log/` for 64-hex tokens (SC-009)
- [X] T083 Run the `/self-review` skill checklist and confirm each commit matches the plan's commit sequence and passes lint/tests on its own

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; blocks all stories.
- **US1 (Phase 3)**: depends on Foundational.
- **US2 (Phase 4)**: depends on Foundational; reuses `send_email_in_bounce` from US1 (T034). If US2 is built before US1, move T033–T034 into US2.
- **US3 (Phase 5)**: depends on Foundational only.
- **US4 (Phase 6)**: depends on US1 (posting path T032) and, for the reply path, US2 (T041).
- **US5 (Phase 7)**: depends on US1 (resolver T028) and US3 (T048–T049 for the toggle).
- **US6 (Phase 8)**: depends on Foundational; reuses gateway hardening from US5 (T067) if present, else introduces it as a shared helper.
- **Polish (Phase 9)**: depends on all stories being done.

### Within Each User Story

- Tests are written alongside the code and land in the same commit.
- Models/migrations → library logic → actions → views/API docs → web UI → visual check.

### Parallel Opportunities

- Setup: T002, T003 in parallel after T001.
- Foundational: T012, T014, T015, T016, T019 in parallel with the T009–T011 chain; T008 and T024 alongside their code.
- After Foundational: US1 and US3 can proceed in parallel (different files except `zerver/tests/test_email_in.py` vs `test_subs.py`).
- Within stories: fixture and test tasks marked [P]; T033 templates; T047 audit enum; T052 and T054 web files.
- Polish: T079 and T080 in parallel.

---

## Parallel Example: User Story 1

```bash
# In parallel once Foundational is done:
Task: "T025 Add .eml fixtures in zerver/tests/fixtures/email/email_in/"
Task: "T026 Tests for US1 acceptance scenarios in zerver/tests/test_email_in.py"
Task: "T033 Create bounce templates in templates/zerver/emails/email_in_bounce.*"
```

## Parallel Example: User Story 3

```bash
Task: "T045 API tests in zerver/tests/test_subs.py"
Task: "T046 Audit log tests in zerver/tests/test_audit_log.py"
Task: "T047 Audit event types in zerver/models/realm_audit_logs.py"
Task: "T052 state_data schema in web/src/state_data.ts"
```

## Parallel Example: User Story 4

```bash
Task: "T056 Fixtures in zerver/tests/fixtures/email/email_in/"
Task: "T057 Attachment/cid tests in zerver/tests/test_email_in.py"
Task: "T058 Remote image tests in zerver/tests/test_email_in_remote_images.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational.
2. Phase 3 (US1): attributed posting with bounces.
3. **Stop and validate**: quickstart scenarios 3, 4, 5, 8, with addresses enabled via `./manage.py shell`.
4. Before any of this is merged, maintainers must review the security decisions (spec D1–D10, research §1, §5, §8, §9) and the migrations, per plan.md "Constitution Check" FLAGs.

### Incremental Delivery

1. Foundation → US1 (MVP) → US2 (both P1) → US3 (self-serve UI) → US4 (content fidelity) → US5 (outside senders) → US6 (catch-all) → Polish.
2. Everything stays behind `EMAIL_IN_ENABLED` (default off), so each increment is safe to deploy.

---

## Notes

- [P] = different files, no dependencies on incomplete tasks.
- Commits follow plan.md's "Planned commit sequence"; never add a fixup commit, amend the original instead.
- Never log or audit tokens, subjects or bodies (FR-041, SC-009).
- Use the `/commit-message` skill for every commit message.

## Implementation notes (recorded during /speckit-implement)

Nobody was available to answer questions; these decisions were made while
implementing and are recorded here for review.

- **IN1 – Rate limiter location (T029)**: `RateLimitedEmailInSender` lives in
  `zerver/lib/email_in.py` next to `RateLimitedEmailInBounce`, not in
  `zerver/lib/email_mirror.py`, because `email_mirror.py` imports `email_in.py`
  for dispatch. `email_in.py` imports the legacy body helpers from
  `email_mirror.py` inside functions to avoid the import cycle.
- **IN2 – Oversize SMTP reply (T007)**: aiosmtpd's `data_size_limit` answers
  `552 Error: Too much mail data`, not the `552 5.3.4 Message too big` text in
  the contract; the code (552) is the same.
- **IN3 – Null return path**: aiosmtpd reports `MAIL FROM:<>` as `"<>"`; the
  handler normalizes it to `""` in the queue event, as the contract requires.
- **IN4 – Export/import (T014)**: `ChannelInboundEmailAddress` is exported and
  its tokens are regenerated on import; `InboundEmailRecord` is not exported.
  `Realm.email_in_catch_all_stream` is reset on import, since the channel must
  be revalidated by an administrator.
- **IN5 – Cleanup cron (T043)**: scheduled with the `zulip::cron` define in
  `puppet/zulip/manifests/app_frontend_once.pp` (daily, like the other
  once-per-cluster cleanup jobs) instead of a static
  `puppet/zulip/files/cron.d/` file.
- **IN6 – Deleted messages (T041)**: `MissedMessageEmailAddress.message`
  cascades on delete, so replies to deleted messages are recorded as
  `ADDRESS_NOT_RECOGNIZED` (no bounce); `MESSAGE_DELETED` has a bounce text
  but no code path currently produces it.
- **IN7 – Rate-limited sender bounces**: use the general bounce limiter
  (5/hour/recipient) rather than a separate 1/hour limit.
- **IN8 – Catch-all realm (T074)**: the organization of a misaddressed email is
  determined only from the channel ID of a well-formed `channel+<id>+…`
  address; reply addresses with unknown tokens and legacy-format addresses are
  dropped. RCPT accepts every well-formed new-format address (250) so the SMTP
  response never reveals which tokens are valid.
- **IN9 – Body format**: email-in addresses prefer the HTML part (converted to
  Markdown) when it has content, so that inline `cid:` images can be placed,
  falling back to plain text. Legacy addresses are unchanged.
- **IN10 – Malformed headers**: header parsing failures (e.g. `Message-ID: <>`
  raises `HeaderParseError`) are treated as missing headers
  (`get_header_values` in `zerver/lib/email_in_auth.py`).
- **IN11 – Channel settings UI (T053)**: the email-in address, toggles and
  "Regenerate address" live in a "Channel email address" modal opened by a
  **Show channel email address** button in channel settings; the legacy
  generator button is relabelled **Generate address for integrations** when
  the server switch is on. Changes are saved immediately.
- **IN12 – API docs (T051/T075)**: `PATCH /realm` is not documented in
  `zulip.yaml`, so `email_in_catch_all_channel_id` is documented in the
  `realm/update_dict` event, the register fields and the changelog entry
  (`api_docs/unmerged.d/ZF-3f9a2c.md`). The three new endpoints are excluded
  from the generated curl-example tests because they need `EMAIL_IN_ENABLED`.
- **IN13 – Verification (T055/T076/T082/T083)**: verified with a Puppeteer
  run (modal, toggles, regenerate confirmation, narrow width, organization
  settings dropdown) with `EMAIL_IN_ENABLED` temporarily set for the test
  server; quickstart scenarios are covered by backend tests, and `var/log/`
  contained no 64-hex tokens. Per the implementation instructions, changes
  were left uncommitted, so the per-commit check of T083 applies once the work
  is split into the planned commits.
