---

description: "Task list for Email-In Channel Posting (Inbound Mail Gateway)"
---

# Tasks: Email-In Channel Posting (Inbound Mail Gateway)

**Input**: Design documents from `specs/001-email-in-channel-posting/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (inbound-email.md, rest-api.md, bounce-notice.md), quickstart.md

**Tests**: Included. The plan's gate G3 and quickstart.md §1 require tests with every change (100% coverage for `zerver/lib/email_mirror*.py`). In Zulip, tests go **in the same commit** as the code they test. So the test tasks below are written next to their implementation tasks, and the "write first, see it fail" order is a recommendation within a commit, not a separate commit.

**Organization**: Tasks are grouped by user story, so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US6)
- Paths are relative to the repository root (Zulip monolith: `zerver/`, `zproject/`, `web/`, `templates/`, `puppet/`, `docs/`, `starlight_help/`)

## Decisions made while generating tasks

Nobody was available to answer questions, so these choices were made here:

1. **Tests are included** (see above), because the plan and quickstart require them.
2. **Structured outcome logging (plan commit 16) is folded into each commit** instead of landing as one commit at the end. The `InboundOutcome` enum and `log_inbound_email_outcome` helper land in Phase 2 (T014). Each story then logs its own outcomes, so no commit adds a code path without its FR-038 log line.
3. **Rate limiters (plan commit 14) are split by story**: per-sender and per-channel-address limits go with US1 (the core posting path), the bounce limit with US5, and the catch-all limit with US6. Each limiter then lands with the code that uses it.
4. **The organization settings UI (plan commit 20) is split**: the attribution toggle goes with US1 and the catch-all dropdown with US6. They touch the same files, so do them in order, never in parallel.
5. **The revoke-reply-addresses UI (plan commit 21) goes with US2**, which owns reply tokens.
6. **Reply-address generation** (`reply+<hex>` in `create_missed_message_address`) goes with US2, not the Phase 2 address-parsing task. Phase 2 only adds the encode/decode helpers.
7. **The plan's "Review items"** (research R1, R6, R7, R9, R13, R14) are **not** resolved by tasks. T074 records them in the PR description for maintainers. Implement the documented decisions as written.

## Commit mapping (plan "Commit plan")

| Plan commit | Tasks |
|-------------|-------|
| 1 Pass SMTP context | T003, T004 |
| 2 Generic RCPT text | T005 |
| 3 Dependencies | T001 |
| 4 Sender verification module | T006–T008 |
| 5 Settings | T002 |
| 6 Address parse/generate | T009, T010 |
| 7 Channel settings | T011, T012 |
| 8 Realm settings | T013 |
| — (routing + logging, prep) | T014–T016 |
| 9 Attribution + policy | T017–T023 |
| 10 Reply hardening | T025–T033 |
| 11 cid: images | T035, T036 |
| 12 Remote images | T037–T041 |
| 13 Bounces | T049–T055 |
| 14 Rate limits | T021 (US1), T052 (US5), T058 (US6) |
| 15 Catch-all | T056–T061 |
| 17 Regenerate endpoint | T042–T044 |
| 18–19 Channel settings UI | T045–T048 |
| 20 Org settings UI | T024 (US1), T062 (US6) |
| 21 Revoke UI | T034 |
| 22 Docs | T063–T066 |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies and server settings that every later task relies on.

- [ ] T001 Add `dkimpy` and `pyspf` to `pyproject.toml`, regenerate `uv.lock` (with `uv lock`), and run `./tools/provision`. Both depend on the already-locked `dnspython` (research R1). Commit alone as `dependencies: Add dkimpy and pyspf.`
- [ ] T002 [P] Add the server settings `EMAIL_IN_ENABLED` (default `False`), `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS` (`[]`), `EMAIL_GATEWAY_REPLY_TOKEN_EXPIRY_DAYS` (`90`), `EMAIL_GATEWAY_MAX_MESSAGE_BYTES` (`25 * 1024 * 1024`) and `EMAIL_GATEWAY_REMOTE_IMAGE_LIMITS` to `zproject/default_settings.py`, with defaults exactly as in data-model.md "Server settings". Document them (commented out) in `zproject/prod_settings_template.py`, near `EMAIL_GATEWAY_PATTERN`. Add a computed `settings`-level helper or check so `EMAIL_IN_ENABLED` is treated as off when `EMAIL_GATEWAY_PATTERN` is empty (research R12).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: SMTP context, sender verification, address grammar, schema, routing and logging. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. With `EMAIL_IN_ENABLED` off, every task here must leave behavior byte-for-byte unchanged (FR-001); existing `zerver/tests/test_email_mirror.py` tests must keep passing untouched.

### SMTP prep (plan commits 1–2)

- [ ] T003 In `zerver/lib/email_mirror_server.py` `ZulipMessageHandler.handle_message`, add `peer_ip` (from `session.peer`), `helo` (from `session.host_name`) and `mail_from` (from `envelope.mail_from`) to the queued `email_mirror` event, as in data-model.md "Queue event: `email_mirror` (extended)". Never read these from message headers.
- [ ] T004 In `zerver/worker/email_mirror.py` `MirrorWorker.consume`, read the optional `peer_ip`/`helo`/`mail_from` keys (old events without them must still work) and pass them to `process_message` in `zerver/lib/email_mirror.py` as an optional keyword-only `smtp_context` argument, unused for now. Extend `zerver/tests/test_email_mirror.py` (SMTP handler tests) and `zerver/tests/test_queue_worker.py` to cover both event shapes. Depends on T003.
- [ ] T005 [P] In `zerver/lib/email_mirror_server.py` `handle_RCPT`, replace the exception text in rejection replies with the fixed string `550 5.1.1 Address not accepting mail` for every unknown/revoked/disabled/archived address (contracts/inbound-email.md "SMTP session behavior"). Keep the realm rate-limit `550 4.7.0` reply unchanged. Set aiosmtpd `data_size_limit` from `settings.EMAIL_GATEWAY_MAX_MESSAGE_BYTES` (research R8). Update the matching assertions in `zerver/tests/test_email_mirror.py`. This is an independently useful hardening fix: open it as a separate PR if possible (AGENTS.md "Open Independently Useful Fixes as Separate PRs").

### Sender verification (plan commit 4)

- [ ] T006 [P] Create `zerver/lib/email_mirror_authentication.py` with the `SenderVerification` dataclass (data-model.md `SenderVerification.verified`, `SenderVerification.source`, `SenderVerification.from_address`, `SenderVerification.detail`) and `verify_sender(message, *, smtp_context) -> SenderVerification`. Implement the trusted-header path exactly as contracts/inbound-email.md "Sender verification" item 1: only the **topmost** `Authentication-Results` header, only if its `authserv-id` is in `settings.EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS`; accept `dmarc=pass header.from=<From domain>` or an aligned `dkim=pass`/`spf=pass`. Messages with zero or several `From` addr-specs are always unverified.
- [ ] T007 In `zerver/lib/email_mirror_authentication.py`, add the built-in path (item 2 of the same contract section), used only when `smtp_context` has a `peer_ip`: `dkim.verify`-style check of each `DKIM-Signature` via `dkimpy`, and `spf.check2(i=peer_ip, s=mail_from, h=helo)` via `pyspf`. Add relaxed alignment by comparing organizational domains from an offline `tldextract.TLDExtract(suffix_list_urls=())`. Give each DNS lookup a 5-second timeout; a timeout means "not verified". Raise `MirrorWorker.MAX_CONSUME_SECONDS` from 5 to 30 in `zerver/worker/email_mirror.py` (research R1). Depends on T006.
- [ ] T008 Create `zerver/tests/test_email_mirror_authentication.py` covering every SC-003 case in quickstart.md §1: trusted topmost header (dmarc/dkim/spf pass, aligned and subdomain-aligned); untrusted `authserv-id`; trusted id that is not topmost; `dmarc=fail`; misaligned `header.d`; zero/multiple `From`; built-in DKIM and SPF pass/fail/misaligned/timeout with DNS mocked via `mock.patch`; ignored `Received-SPF`, `ARC-*` and `X-*` headers. Add any needed fixtures under `zerver/tests/fixtures/email/`. Depends on T007.

### Address grammar (plan commit 6)

- [ ] T009 In `zerver/lib/email_mirror_helpers.py`, add encoders and a parser for the grammar in contracts/inbound-email.md "Address grammar": encode `channel+<channel_id>+<token>[+flags]` (only when `EMAIL_IN_ENABLED` is on) and `reply+<token>`; parse in the order `postmaster`, `reply`, legacy `mm`, `channel`, legacy `[slug.]token`, accepting `+` or `.` separators and matching keywords and hex case-insensitively. Resolution of the new channel form must require both the token and the id to match one row (data-model.md `ChannelEmailAddress.email_token`, `ChannelEmailAddress.channel`). The legacy encoder must omit the slug when the slug is `reply`, `channel` or starts with `mm` (research R2). Update `zerver/lib/email_mirror.py` `decode_stream_email_address` callers and `redact_email_address` so new-format tokens are redacted too (FR-038).
- [ ] T010 Extend `zerver/tests/test_email_mirror.py` with parser/encoder tests: every grammar form, both separators, upper-case hex, `channel+<other_id>+<valid token>` rejected (FR-005), legacy addresses unchanged (FR-003), slug collision cases, and `redact_email_address` on each new form (no 32-hex token left in output). Depends on T009.

### Schema and settings API (plan commits 7–8)

- [ ] T011 Add `Stream.email_in_enabled` and `Stream.email_in_unverified_sender_policy` per data-model.md (`Stream.email_in_enabled`, `Stream.email_in_unverified_sender_policy`), with an `EmailInUnverifiedSenderPolicyEnum` in `zerver/models/streams.py`. Add both to `Stream.API_FIELDS`, `Stream.property_types` and the stream event schema (`zerver/lib/event_schema.py`, `zerver/lib/event_types.py`). Generate the migration `zerver/migrations/0819_stream_email_in_settings.py` with `./manage.py makemigrations` (schema only, `db_default`, research R14). Accept both as `PATCH /streams/{stream_id}` parameters in `zerver/views/streams.py`, editable only by `can_administer_channel_group`, writing `CHANNEL_PROPERTY_CHANGED` through `zerver/actions/streams.py`. Add `web/src/stream_types.ts` schema fields so the web app parses the new keys.
- [ ] T012 Document T011's API changes in `zerver/openapi/zulip.yaml` (channel objects, `PATCH /streams/{stream_id}` parameters, `stream`/`update` event) and add a new `api_docs/unmerged.d/ZF-<random>.md` changelog entry (create the directory if absent), following `.claude/rules/api-changelog.md` and contracts/rest-api.md §3. Add tests in `zerver/tests/test_subs.py` (permission, validation of the enum values, audit log) and `zerver/tests/test_events.py` (event schema). Depends on T011.
- [ ] T013 Add `Realm.email_in_sender_attribution_enabled` and `Realm.email_in_catch_all_channel` per data-model.md (`Realm.email_in_sender_attribution_enabled`, `Realm.email_in_catch_all_channel`) in `zerver/models/realms.py`, with the migration `zerver/migrations/0820_realm_email_in_settings.py`. Expose them as `realm_email_in_sender_attribution_enabled` and `realm_email_in_catch_all_channel_id` (`-1` when disabled) in register data (`zerver/lib/events.py`), the `realm`/`update_dict` event schema, and `PATCH /realm` in `zerver/views/realm.py`. Reuse the `moderation_request_channel` setter in `zerver/actions/realm_settings.py`, adding the rule that the catch-all channel must be `invite_only` and not `is_web_public` (`400 "The catch-all channel for email must be a private channel."`). Also add `server_email_in_enabled` to register (contracts/rest-api.md §6). Document everything in `zerver/openapi/zulip.yaml` plus a `api_docs/unmerged.d/ZF-<random>.md` entry. Tests in `zerver/tests/test_realm.py` and `zerver/tests/test_events.py`. Depends on T011 (migration numbering).

### Routing and outcome logging

- [ ] T014 In `zerver/lib/email_mirror.py`, add the `InboundOutcome` enum and the `InboundRoute` types (`ChannelRoute`, `ReplyRoute`, `CatchAllRoute`, `Unroutable`) from data-model.md "Transient (in-memory) types", and a `log_inbound_email_outcome(...)` helper that writes exactly one `logger.info` line per email with the fields in data-model.md "Inbound email event (log record)". Redact the local part of `claimed_from` and pass gateway addresses through `redact_email_address`. Depends on T009.
- [ ] T015 In `zerver/lib/email_mirror.py`, add `resolve_inbound_route(rcpt_to)` that uses T009's parser and applies the "accepting mail" rules in data-model.md "Validation and resolution" (`ChannelEmailAddress.deactivated`, channel `deactivated`, `Stream.email_in_enabled`), returning `Unroutable("address_not_accepting_mail")` on failure. Leave catch-all resolution as `Unroutable` for now (US6 extends it). Add a new `process_message` branch, taken only when `EMAIL_IN_ENABLED` is on, that calls `verify_sender` (T006–T007) and `resolve_inbound_route`, then dispatches to today's `process_stream_message` / `process_missed_message` unchanged and logs the outcome via T014. Update `validate_to_address` to use the same resolver when `EMAIL_IN_ENABLED` is on. Depends on T004, T007, T011, T014.
- [ ] T016 Extend `zerver/tests/test_email_mirror.py`: with `EMAIL_IN_ENABLED` off, assert the old path is taken (FR-001); with it on, assert disabled channel, archived channel and deactivated address produce `address_not_accepting_mail`, and that each processed email emits exactly one outcome log line with no full token (`assertLogs`). Depends on T015.

**Checkpoint**: Foundation ready. With `EMAIL_IN_ENABLED` on, mail routes through the new path but still posts exactly as today.

---

## Phase 3: User Story 1 - Email a channel and have the post appear as me (Priority: P1) 🎯 MVP

**Goal**: Verified senders who are eligible realm members post as themselves. Everyone else follows the channel's unverified-sender policy.

**Independent Test**: With `EMAIL_IN_ENABLED` on and `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS = ["dev.zulip.test"]`, send a fixture with a trusted `Authentication-Results` header from Hamlet to `#Denmark`'s new-format address. The message is posted by King Hamlet in the subject's topic with client `ZulipEmailGateway` (quickstart.md §2 steps 3–5).

### Tests for User Story 1

- [ ] T017 [P] [US1] Add verified and forged fixtures in `zerver/tests/fixtures/email/` (trusted header pass, no header, untrusted authserv-id, non-topmost trusted header).
- [ ] T018 [US1] Add attribution tests to `zerver/tests/test_email_mirror.py` covering quickstart.md §1 rows US1-1, US1-2, US1-3, US1-5, FR-012: posted as the member with topic from subject and client `ZulipEmailGateway`; forged senders never attributed and posted by `ChannelEmailAddress.sender` with `**From (unverified):**`, or not posted under `reject`; member who cannot post → nothing posted and outcome `permission_denied`; `From` matching another realm's user, a deactivated user, a bot, or a mirror dummy → fallback path; realm attribution off → fallback path; empty and long subjects follow existing topic rules (US1-4, FR-017); wildcard mention permission is enforced for attributed senders (FR-019). Depends on T017.

### Implementation for User Story 1

- [ ] T019 [US1] In `zerver/lib/email_mirror.py`, add `resolve_attributed_sender(realm, verification)` per research R5: returns a user only when `EMAIL_IN_ENABLED` is on, `Realm.email_in_sender_attribution_enabled` (data-model.md) is true, `SenderVerification.verified` is true, and `get_user_by_delivery_email` in the channel's realm (data-model.md `ChannelEmailAddress.realm`) finds a user who is active, not a bot and not a mirror dummy (FR-010, FR-013).
- [ ] T020 [US1] In `zerver/lib/email_mirror.py`, split channel posting into an attributed path and a fallback path. Attributed: `check_send_message(sender=user, client=get_client("ZulipEmailGateway"), …)`, with uploads owned by that user; catch `JsonableError` as `permission_denied` (FR-015, FR-018, FR-019). Fallback: apply `Stream.email_in_unverified_sender_policy` (data-model.md); for `post_as_fallback_sender`, keep `check_access_for_channel_email_address` + `internal_send_stream_message(..., email_gateway=True)` as `ChannelEmailAddress.sender` (data-model.md) and always prepend `**From (unverified):** <claimed From>`; for `reject`, post nothing with outcome `rejected_unverified_sender`. Log each outcome with T014's helper. Depends on T019.
- [ ] T021 [US1] Add `RateLimitedEmailMirrorSender` (key: sha256 of lowercased claimed `From`) and `RateLimitedChannelEmailAddressMirror` (key: `ChannelEmailAddress.id`) next to `RateLimitedRealmMirror` in `zerver/lib/email_mirror.py`, with rules `RATE_LIMITING_MIRROR_SENDER_RULES` / `RATE_LIMITING_MIRROR_CHANNEL_ADDRESS_RULES` in `zproject/computed_settings.py` (defaults in research R10). Enforce them in the worker path only when `EMAIL_IN_ENABLED` is on; a blocked email gets outcome `rate_limited` and is logged. Add tests to `zerver/tests/test_email_mirror.py`. Depends on T020.
- [ ] T022 [US1] Update `get_stream_email_address` in `zerver/views/streams.py` to return the new-format address when `EMAIL_IN_ENABLED` is on, and to return `400 "Email posting is disabled for this channel."` when `Stream.email_in_enabled` (data-model.md) is false (contracts/rest-api.md §1). Document in `zerver/openapi/zulip.yaml` with an `api_docs/unmerged.d/ZF-<random>.md` entry, and test in `zerver/tests/test_channel_fetch.py` (or wherever `get_stream_email_address` is tested today; find with `git grep get_stream_email_address zerver/tests`).
- [ ] T023 [US1] Extend `send_to_email_mirror` in `zerver/management/commands/send_to_email_mirror.py` only if it cannot already pass a fixture with an `Authentication-Results` header to a new-format address. Then do the manual check in quickstart.md §2 steps 3–5.
- [ ] T024 [US1] Add an "Attribute emails to verified senders" toggle for `realm_email_in_sender_attribution_enabled` to organization settings, shown only when `server_email_in_enabled` is true: template under `web/templates/settings/` (next to the moderation request channel setting), wiring in `web/src/settings_org.ts`, state schema in `web/src/state_data.ts`, and event handling in `web/src/server_events_dispatch.js`. Add node tests in `web/tests/settings_org.test.cjs` and `web/tests/dispatch.test.cjs`, and check with the visual-test skill (light/dark, narrow widths). Copy and placement are proposals (plan review item 6).

**Checkpoint**: US1 is fully functional and testable on its own. This is the MVP.

---

## Phase 4: User Story 2 - Reply by email to a channel message (Priority: P1)

**Goal**: Channel notification emails carry an expiring, revocable `reply+<token>` address, and replies post as the token's user into the message's current channel and topic.

**Independent Test**: Trigger a channel message notification for Hamlet, reply to its `Reply-To` address (after moving the topic), and confirm the reply posts as Hamlet in the current topic (quickstart.md §1 rows US2-*).

### Tests for User Story 2

- [ ] T025 [P] [US2] Add tests to `zerver/tests/test_message_notification_emails.py`: with `EMAIL_IN_ENABLED` on, channel and DM notifications use `Reply-To: reply+<hex32>@<gateway>`; with it off, the `mm…` form is unchanged; with no `EMAIL_GATEWAY_PATTERN`, `noreply` is used.
- [ ] T026 [US2] Add reply tests to `zerver/tests/test_email_mirror.py` covering quickstart.md §1 rows US2-1 to US2-5 and FR-023/FR-025: reply after a topic move/rename lands in the current topic; reply after losing channel access → `permission_denied`, no content in any bounce; expired token (`MissedMessageEmailAddress.timestamp` older than the expiry) → `conversation_unavailable`; revoked or deleted-message token → `conversation_unavailable`; deactivated token user → nothing posted; verified `From` ≠ token user → `sender_mismatch`, not posted; unverified `From` → posted as token user; legacy `mm…` tokens and DM replies still work.

### Implementation for User Story 2

- [ ] T027 [US2] In `create_missed_message_address` in `zerver/lib/email_mirror.py`, when `EMAIL_IN_ENABLED` is on, store a plain 32-hex token and return the `reply+<token>` address built with T009's encoder (data-model.md `MissedMessageEmailAddress.email_token`). Leave the `mm`-prefixed path unchanged when off. Notifications in `zerver/lib/email_notifications.py` pick it up via `Reply-To` (FR-009). Depends on T009.
- [ ] T028 [US2] In `process_missed_message` in `zerver/lib/email_mirror.py`, apply the "Usability checks" from data-model.md "Reply token" in order, when `EMAIL_IN_ENABLED` is on: expiry from `MissedMessageEmailAddress.timestamp` and `settings.EMAIL_GATEWAY_REPLY_TOKEN_EXPIRY_DAYS`; `MissedMessageEmailAddress.user_profile` must be active; a verified `From` must equal `user_profile.delivery_email` case-insensitively (FR-022); for channel messages, re-read `MissedMessageEmailAddress.message`, check `has_message_access`, and send with `check_send_message` into its current channel and topic (FR-021). Log each outcome with T014's helper. DM replies keep today's send path, with only the expiry and mismatch checks added (research R6).
- [ ] T029 [US2] Add `USER_EMAIL_REPLY_ADDRESSES_REVOKED = 136` to `AuditLogEventType` in `zerver/models/realm_audit_logs.py` (data-model.md "Summary of schema changes"; confirm 136 is still free with `git grep "= 136" zerver/models/realm_audit_logs.py`).
- [ ] T030 [US2] Add `do_revoke_email_reply_addresses(user_profile)` in `zerver/actions/user_settings.py` that deletes all of the user's `MissedMessageEmailAddress` rows and writes a `USER_EMAIL_REPLY_ADDRESSES_REVOKED` audit log entry with `extra_data = {"count": n}`. Depends on T029.
- [ ] T031 [US2] Add the endpoint `DELETE /users/me/email_reply_addresses` in `zerver/views/users.py` and route it in `zproject/urls.py`, returning `revoked_count` (contracts/rest-api.md §5). Document in `zerver/openapi/zulip.yaml` with an `api_docs/unmerged.d/ZF-<random>.md` entry. Test in `zerver/tests/test_users.py` (response, audit log, previously issued token now gives `conversation_unavailable`). Depends on T030.
- [ ] T032 [P] [US2] Create the management command `zerver/management/commands/delete_expired_email_reply_addresses.py` that deletes `MissedMessageEmailAddress` rows whose `timestamp` is older than `EMAIL_GATEWAY_REPLY_TOKEN_EXPIRY_DAYS` (data-model.md "Reply token" state transitions). Test it in `zerver/tests/test_management_commands.py`.
- [ ] T033 [US2] Install the daily cleanup as a `zulip::cron { 'delete-expired-email-reply-addresses': … }` entry in `puppet/zulip/manifests/app_frontend_once.pp`, following the `delete-old-unclaimed-attachments` entry. Depends on T032.
- [ ] T034 [US2] Add a "Revoke email reply addresses" button (with a confirm dialog) to Account & privacy settings: template under `web/templates/settings/`, logic in `web/src/settings_account.ts`, calling `DELETE /json/users/me/email_reply_addresses`, shown only when `server_email_in_enabled` is true. Add node tests under `web/tests/` and check with the visual-test skill. Depends on T031.

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Ticketing system posts updates with attachments intact (Priority: P2)

**Goal**: Attachments and inline `cid:` images are uploaded in place, oversized attachments become a note, and public remote images are fetched in the background and stored as uploads.

**Independent Test**: Send an email with a PDF, an inline `cid:` image and a public remote image (mocked). The PDF is linked, the inline image renders at its position, and the remote image becomes an upload after the deferred work runs (quickstart.md §1 rows US3-*).

### Tests for User Story 3

- [ ] T035 [P] [US3] Add fixtures to `zerver/tests/fixtures/email/` (HTML with `cid:` image and plain-text alternative, HTML with remote `<img>` tags, oversized attachment) and tests in `zerver/tests/test_email_mirror.py`: PDF uploaded, linked and counted in the realm quota (US3-1); `cid:` image inline at its position, HTML preferred over text when it has `cid:` references (US3-2); oversized attachment → rest posted with the "too large" note (US3-5); attachment-only email gets `(No email body)` plus links; uploads owned by the posting user (attributed user or fallback sender, US3-6).

### Implementation for User Story 3

- [ ] T036 [US3] In `extract_and_upload_attachments` in `zerver/lib/email_mirror.py`, build a `Content-ID` → MIME part map, upload `cid:` parts first as the posting user, rewrite `<img src="cid:…">` to the upload URL before `convert_html_to_markdown`, prefer the HTML part when it has `cid:` references, and turn `ZulipUploadError`/quota/size errors into `*(Attachment "<name>" was too large to include.)*` (research R7, FR-027). Keep behavior unchanged when `EMAIL_IN_ENABLED` is off. Depends on T035.
- [ ] T037 [P] [US3] Create `zerver/lib/email_mirror_remote_images.py` with a fetch function using `OutgoingSession(role="email_mirror_images", timeout=5)`, redirects off and at most 3 followed manually; reject non-http(s) schemes, userinfo and ports other than 80/443; refuse any hop whose host resolves to a non-`is_global` address; read with `stream=True` up to the byte caps; accept only `image/*` that pass `libvips_check_image`; enforce every limit in `settings.EMAIL_GATEWAY_REMOTE_IMAGE_LIMITS`; and do nothing at all if no outbound proxy is configured (contracts/inbound-email.md "Remote image fetching", FR-028, FR-029).
- [ ] T038 [P] [US3] Add `do_update_message_content_for_email_images` to `zerver/actions/message_edit.py`, modeled on `do_update_embedded_data`: replace content, re-render, call `check_attachment_reference_change`, add no edit history, leave `last_edit_time` alone, and send `update_message` with `rendering_only: true` (research R7; plan review item 2).
- [ ] T039 [US3] In `zerver/lib/email_mirror.py` HTML conversion, turn external `<img src>` into plain Markdown links; after a channel or reply post (never catch-all) with `EMAIL_IN_ENABLED` on, queue a `deferred_work` event of type `email_mirror_fetch_remote_images` with the payload in data-model.md "Queue event: `deferred_work` type `email_mirror_fetch_remote_images`". Add the handler in `zerver/worker/deferred_work.py` that fetches (T037), uploads as the posting user within quota, and rewrites links via T038. Depends on T036, T037, T038.
- [ ] T040 [US3] Create `zerver/tests/test_email_mirror_remote_images.py` covering SC-005 with zero fetches for 127.0.0.1, 10/8, 169.254.169.254, `[::1]`, a DNS name resolving to a private IP (mock `socket.getaddrinfo`), a redirect to a private IP, userinfo URLs and odd ports; plus a public host success (mocked with `responses`), non-image content type, size/count/total/time limits, no proxy configured, and message posted even when every image fails. Depends on T039.
- [ ] T041 [US3] Add `zerver/tests/test_queue_worker.py` coverage for the new `deferred_work` event type, and a test in `zerver/tests/test_email_mirror.py` asserting no remote-image event is queued when `EMAIL_IN_ENABLED` is off. Depends on T039.

**Checkpoint**: US1–US3 work independently.

---

## Phase 6: User Story 4 - Admin views, shares, and controls channel addresses (Priority: P2)

**Goal**: Channel settings show the new address with copy and regenerate controls, an email-in toggle and the unverified-sender policy. Regeneration kills the old address immediately.

**Independent Test**: As Iago, open `#Denmark` settings, copy the address, regenerate it (old address now rejected), and turn email-in off (mail no longer posted) (quickstart.md §2 steps 2 and 6).

### Implementation for User Story 4

- [ ] T042 [US4] Add `CHANNEL_EMAIL_ADDRESS_REGENERATED = 610` to `AuditLogEventType` in `zerver/models/realm_audit_logs.py` (data-model.md "Summary of schema changes"; confirm 610 is free).
- [ ] T043 [US4] Add `do_regenerate_channel_email_addresses(channel, *, acting_user, all_addresses)` to `zerver/actions/streams.py`: replace `ChannelEmailAddress.email_token` (data-model.md) in place with `secrets.token_hex(16)` for the caller's own rows (`ChannelEmailAddress.creator` = caller) or for all of the channel's rows, writing one `CHANNEL_EMAIL_ADDRESS_REGENERATED` audit entry per row with `extra_data = {"channel_email_address_id": …}` and never the token (research R3, FR-007). Depends on T042.
- [ ] T044 [US4] Add `POST /streams/{stream_id}/email_address/regenerate` in `zerver/views/streams.py` and `zproject/urls.py`, with `all_addresses` and `sender_id` parameters and the authorization and error rules in contracts/rest-api.md §2. Document in `zerver/openapi/zulip.yaml` plus a `api_docs/unmerged.d/ZF-<random>.md` entry. Test in `zerver/tests/test_subs.py` or the module that tests `get_stream_email_address`: creator regenerates own rows; channel admin regenerates all; non-admin with `all_addresses=true` rejected; old token now gives `address_not_accepting_mail`, new token works (US4-4); audit log has no token. Depends on T043.
- [ ] T045 [US4] Add tests to `zerver/tests/test_email_mirror.py` for US4-2, US4-3, US4-5: users who cannot post or cannot see a private channel get an error from `GET /streams/{stream_id}/email_address`; mail to a channel with `Stream.email_in_enabled` false or an archived channel is not posted.
- [ ] T046 [US4] Update `web/templates/stream_settings/copy_email_address_modal.hbs` and `web/src/stream_edit.ts` to show the new-format address with the copy control and a "Regenerate address" button (confirm dialog) for the creator and channel admins, calling T044's endpoint. Keep the existing address-builder checkboxes working. Depends on T044.
- [ ] T047 [US4] Add an "Allow posting by email" toggle and an "Unverified senders" dropdown (post with unverified label / reject) to `web/templates/stream_settings/stream_settings.hbs`, wired through `web/src/stream_settings_components.ts` and `web/src/stream_edit.ts`, editable only by channel admins and shown only when `server_email_in_enabled` is true. Handle the `stream`/`update` events in `web/src/server_events_dispatch.js` / stream data code. Depends on T011.
- [ ] T048 [US4] Add node tests in `web/tests/stream_edit.test.cjs`, `web/tests/stream_settings_ui.test.cjs` and `web/tests/dispatch_subs.test.cjs` for T046–T047, run `./tools/test-js-with-node`, and check the modal and settings with the visual-test skill (light/dark, narrow widths, long addresses). Depends on T046, T047.

**Checkpoint**: US1–US4 work independently.

---

## Phase 7: User Story 5 - Senders learn why their email didn't post (Priority: P3)

**Goal**: Verified, non-automated senders get one rate-limited notice with a plain reason, and nothing is ever sent to forged or automated senders.

**Independent Test**: As a verified sender, send an email the member cannot post. Exactly one bounce is queued, with the reason and a truncated excerpt of the sender's own text and no channel name (quickstart.md §1 bounce rows).

### Tests for User Story 5

- [ ] T049 [P] [US5] Create `zerver/tests/test_email_mirror_bounce.py` covering contracts/bounce-notice.md "When it is sent" and quickstart.md §1 rows US5-2, US5-3, US5-4, SC-008: unverified sender, `Auto-Submitted`, `multipart/report`, empty `mail_from`, `Precedence: bulk|junk|list`, `X-Autoreply`/`X-Autorespond`, rate limit exceeded → no bounce and a `suppressed:<why>` log; unknown, revoked and disabled addresses → identical text; excerpt truncated to 1,000 characters and omitted for `malformed`; no channel name, topic or other people's content in any rendered notice; `Auto-Submitted: auto-replied`, `In-Reply-To` and `References` headers set.

### Implementation for User Story 5

- [ ] T050 [P] [US5] Create the templates `templates/zerver/emails/email_mirror_bounce.subject.txt`, `email_mirror_bounce.html` and `email_mirror_bounce.txt` with only the closed set of context variables and the English reason texts in contracts/bounce-notice.md (data-model.md `BounceReason`). Build them with the existing email template pipeline (see how `missed_message.*` are compiled; run `tools/inline-email-css` if required).
- [ ] T051 [US5] Create `zerver/lib/email_mirror_bounce.py` with the `BounceReason` enum (data-model.md) and `maybe_send_bounce(message, *, verification, reason, excerpt_source, smtp_context)` that applies every suppression rule in contracts/bounce-notice.md, then queues the email via `queue_event_on_commit("email_senders", …)` from `FromAddress.NOREPLY` with the headers in that contract. Return `sent` or `suppressed:<why>` for T014's log line. Depends on T050.
- [ ] T052 [US5] Add `RateLimitedEmailMirrorBounce` (key: sha256 of lowercased `From`, rules `RATE_LIMITING_MIRROR_BOUNCE_RULES` = 5/h, 20/day in `zproject/computed_settings.py`, research R10) and use it in `maybe_send_bounce` in `zerver/lib/email_mirror_bounce.py`. Depends on T051.
- [ ] T053 [US5] Wire `maybe_send_bounce` into every failure outcome in `zerver/lib/email_mirror.py` per contracts/inbound-email.md "Processing decision table": `permission_denied`, `too_large` (IMAP path), `malformed`, `address_not_accepting_mail` (unroutable when verified), `conversation_unavailable` (with `conversation_url` only for an expired token whose user can still access the message). Never bounce `sender_mismatch`, `rejected_unverified_sender`, `rate_limited` or catch-all. Depends on T052, T020, T028.
- [ ] T054 [US5] Handle malformed MIME and undecodable bodies in `zerver/worker/email_mirror.py` / `zerver/lib/email_mirror.py` as outcome `malformed` (nothing posted, bounce if verified), and add an IMAP-path size check against `EMAIL_GATEWAY_MAX_MESSAGE_BYTES` in `zerver/management/commands/email_mirror.py` that yields `too_large`. Add tests in `zerver/tests/test_email_mirror.py`. Depends on T053.
- [ ] T055 [US5] Add end-to-end tests in `zerver/tests/test_email_mirror.py` for US1-3 and US5-1: a verified member without permission gets exactly one `permission_denied` notice (check the queued `email_senders` event), and an oversized email from a verified sender gets one `too_large` notice with the limit. Depends on T053.

**Checkpoint**: US1–US5 work independently.

---

## Phase 8: User Story 6 - Misaddressed mail is held for admins (Priority: P3)

**Goal**: When an admin has chosen a private catch-all channel, unresolvable mail for that realm is posted there by the Email Gateway bot, labeled unverified, with a redacted `To`.

**Independent Test**: Set a private catch-all channel, send to `channel+<Denmark id>+<wrong hex>@…`, and confirm the Email Gateway bot posts it there with `**From (unverified):**` and a redacted `**To:**` (quickstart.md §2 step 7).

### Tests for User Story 6

- [ ] T056 [P] [US6] Add catch-all tests to `zerver/tests/test_email_mirror.py` covering quickstart.md §1 "Catch-all" row and US6-1 to US6-4, FR-035, FR-036: disabled → dropped and logged; enabled → posted by the Email Gateway bot with unverified labels, redacted `To`, no remote-image event and no bounce; valid address that fails permission/disabled/archive → never routed to catch-all; single-realm server with unparseable address → routed; multi-realm server with unparseable address → dropped; rate limit hit → dropped and logged.

### Implementation for User Story 6

- [ ] T057 [US6] Extend `resolve_inbound_route` in `zerver/lib/email_mirror.py` with the catch-all rules in research R9: a `channel+<id>+<wrong token>` address uses the realm of channel `<id>`; any other unresolvable address uses the only non-internal, non-deactivated realm if there is exactly one; otherwise `Unroutable`. Return `CatchAllRoute` only when that realm's `Realm.email_in_catch_all_channel` (data-model.md) is set. Never return it for addresses that resolved but are not accepting mail (FR-036). Update `validate_to_address` to accept these at RCPT time. Depends on T015.
- [ ] T058 [US6] Add `RateLimitedEmailMirrorCatchAll` (key: realm; rules `RATE_LIMITING_MIRROR_CATCH_ALL_RULES` = 10/min, 100/h in `zproject/computed_settings.py`), enforced at RCPT time in `validate_to_address` and in the worker, in `zerver/lib/email_mirror.py`. Depends on T057.
- [ ] T059 [US6] Add the catch-all posting path in `zerver/lib/email_mirror.py`: post with `internal_send_stream_message` as the Email Gateway bot into `Realm.email_in_catch_all_channel` (data-model.md), with preamble `**From (unverified):** …` and `**To:** <redact_email_address(original)>`, attachments uploaded as the bot, no remote images, no bounce, outcome `posted_catch_all` (FR-035). Depends on T057, T058.
- [ ] T060 [US6] In `zerver/actions/streams.py` (archive and privacy-change actions), clear `Realm.email_in_catch_all_channel` (data-model.md) when that channel is archived or made public or web-public, via the T013 realm setter so an event and audit log are emitted. Test in `zerver/tests/test_subs.py` / `zerver/tests/test_realm.py`.
- [ ] T061 [US6] Add `zerver/tests/test_realm.py` tests for setting `email_in_catch_all_channel_id` to a public or web-public channel (rejected with the contract's error, US6-3), to an archived channel (rejected), and to `-1` (disabled).
- [ ] T062 [US6] Add a "Catch-all channel for misaddressed email" dropdown listing only private channels to organization settings, next to the moderation request channel dropdown: template under `web/templates/settings/`, wiring in `web/src/settings_org.ts`, events in `web/src/server_events_dispatch.js`. Add tests in `web/tests/settings_org.test.cjs` and check with the visual-test skill. Do after T024 (same files).

**Checkpoint**: All user stories work independently.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, full verification and review preparation.

- [ ] T063 [P] Update `starlight_help/src/content/docs/message-a-channel-by-email.mdx` with the new address format, regeneration, the per-channel toggle, sender attribution and its verification requirement, and the unverified-sender policy (FR-041). Read `docs/documentation/helpcenter.md` first.
- [ ] T064 [P] Update `starlight_help/src/content/docs/using-zulip-via-email.mdx` with reply-by-email for channel messages, reply-address expiry, and revoking reply addresses (FR-041).
- [ ] T065 [P] Update `docs/production/email-gateway.md` with `EMAIL_IN_ENABLED`, `EMAIL_GATEWAY_TRUSTED_AUTHSERV_IDS`, `EMAIL_GATEWAY_REPLY_TOKEN_EXPIRY_DAYS`, `EMAIL_GATEWAY_MAX_MESSAGE_BYTES`, `EMAIL_GATEWAY_REMOTE_IMAGE_LIMITS`, the new rate limits (research R10), the outbound proxy requirement for remote images, catch-all routing on single- vs multi-realm servers, and the fact that raw MIME is not retained (FR-040).
- [ ] T066 Document catch-all routing and the organization-level attribution setting in the help center (in `message-a-channel-by-email.mdx` or a new linked section), then run `./tools/test-help-documentation`. Depends on T063.
- [ ] T067 [P] Audit every new log call in `zerver/lib/email_mirror*.py` and `zerver/worker/` for full tokens and unredacted addresses; add an `assertLogs` test in `zerver/tests/test_email_mirror.py` that runs one email per outcome and asserts no 32-hex string appears (FR-038).
- [ ] T068 Run `./tools/test-backend --coverage` on the modules listed in quickstart.md §1 and bring `zerver/lib/email_mirror*.py` back to 100% (use the fix-backend-coverage skill if needed).
- [ ] T069 [P] Run `./tools/test-migrations` for `zerver/migrations/0819_*.py` and `0820_*.py`, and renumber them if upstream has added migrations meanwhile.
- [ ] T070 [P] Run `./tools/test-js-with-node` and fix any coverage gaps (use the debug-node-coverage skill if needed).
- [ ] T071 Run `./tools/lint` on all changed files (includes mypy) and fix issues.
- [ ] T072 Do the full manual check in quickstart.md §2 (steps 1–9) in `./tools/run-dev`, including `/emails/` for `Reply-To` and bounce content.
- [ ] T073 Order and squash commits per the "Commit mapping" table above so each passes lint and tests on its own (use the git-rebase and commit-message skills), and confirm with `EMAIL_IN_ENABLED` off that the full `zerver.tests.test_email_mirror` suite passes at every commit.
- [ ] T074 Run the self-review skill, then draft the PR description with the pr-description skill, listing the plan's "Review items" 1–7 for maintainer discussion (security trust model, content rewrite without edit history, catch-all realm resolution, migrations, DM reply hardening, UI copy/placement, server-level reply expiry). Open T005 as its own PR first.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. T006–T008 need T001; most tasks need T002. Blocks all user stories.
- **US1 (Phase 3)**, **US2 (Phase 4)**: Depend only on Phase 2. Can run in parallel.
- **US3 (Phase 5)**: Depends on Phase 2. T036's "posting user" owner logic is simplest after T020 (US1), but works with the fallback sender alone.
- **US4 (Phase 6)**: Depends on Phase 2 (T011 for the toggle). T022 (US1) supplies the new-format address the modal shows; do US4 after US1 or include T022 first.
- **US5 (Phase 7)**: T053 wires into the US1 (T020) and US2 (T028) outcome paths, so do US5 after US1 and US2.
- **US6 (Phase 8)**: Depends on Phase 2 (T013, T015). T062 must follow T024 (same files). Independent of US3–US5.
- **Polish (Phase 9)**: After the desired stories are done.

### User Story Dependencies

```text
Phase 1 → Phase 2 ─┬─> US1 (P1, MVP) ─┬─> US4 (P2) 
                   │                   ├─> US5 (P3, also needs US2)
                   ├─> US2 (P1) ───────┘
                   ├─> US3 (P2)
                   └─> US6 (P3; T062 after T024)
                                         └──> Phase 9
```

### Within Each User Story

- Fixtures and tests are written alongside the code and land in the same commit.
- Models and enums → library functions → actions → views/endpoints → web UI → node tests and visual check.
- `zerver/lib/email_mirror.py` is touched by most stories: tasks in that file are never [P] with each other.

### Parallel Opportunities

- Phase 1: T002 alongside T001.
- Phase 2: T005 and T006 in parallel with T003/T004; T009 in parallel with T006–T008; T011 in parallel with T006–T010.
- After Phase 2: US1, US2, US3 and US6 can proceed in parallel (different developers), with `zerver/lib/email_mirror.py` merges coordinated.
- Within US3: T037 (new module) and T038 (`message_edit.py`) in parallel with T035/T036.
- Within US5: T049 (tests) and T050 (templates) in parallel.
- Polish: T063, T064, T065, T067, T069, T070 in parallel.

---

## Parallel Example: User Story 3

```bash
# Different files, no shared dependencies:
Task: "T035 Add cid:/remote-image/oversized fixtures and attachment tests in zerver/tests/test_email_mirror.py"
Task: "T037 Create zerver/lib/email_mirror_remote_images.py with safe fetch and limits"
Task: "T038 Add do_update_message_content_for_email_images to zerver/actions/message_edit.py"
```

## Parallel Example: User Story 2

```bash
Task: "T025 Reply-To tests in zerver/tests/test_message_notification_emails.py"
Task: "T032 Create delete_expired_email_reply_addresses management command"
```

## Parallel Example: User Story 5

```bash
Task: "T049 Create zerver/tests/test_email_mirror_bounce.py"
Task: "T050 Create templates/zerver/emails/email_mirror_bounce.{subject.txt,html,txt}"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup (T001–T002).
2. Phase 2: Foundational (T003–T016). This is the large, critical part.
3. Phase 3: US1 (T017–T024).
4. **STOP and VALIDATE**: quickstart.md §2 steps 3–5 and the US1 rows in §1.
5. Everything is still behind `EMAIL_IN_ENABLED` (default off), so each merged commit is safe to deploy.

### Incremental Delivery

1. Setup + Foundational → new routing path, no visible change.
2. US1 → attribution (MVP).
3. US2 → reply-by-email hardening and revoke.
4. US3 → attachment and image fidelity.
5. US4 → admin controls in channel settings.
6. US5 → bounce notices.
7. US6 → catch-all.
8. Polish → docs, coverage and the PR. Docs land last, so users only see documentation once the feature is complete.

### Parallel Team Strategy

1. Everyone finishes Setup + Foundational together.
2. Then: Developer A takes US1 then US5; Developer B takes US2; Developer C takes US3; Developer D takes US4 then US6.
3. Coordinate changes to `zerver/lib/email_mirror.py` and `zerver/openapi/zulip.yaml`, which several stories touch.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- [Story] labels map tasks to spec.md user stories for traceability.
- Do not reference line numbers in code comments or commit messages; use symbol names (AGENTS.md).
- Each `api_docs/unmerged.d/ZF-<random>.md` entry needs a random six-character id; follow `.claude/rules/api-changelog.md`.
- If `zerver/migrations/0818_*` is no longer the latest after rebasing, renumber 0819/0820 accordingly.
