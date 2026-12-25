---

description: "Task list for Email-In Channel Posting"
---

# Tasks: Email-In Channel Posting

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (decisions R1–R16), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests with every change, and SC-004 to SC-007 and SC-011 are defined by tests. Tests must run offline.

**Organization**: Tasks are grouped by user story. Paths are relative to the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story from spec.md (US1–US7)
- "R4", "FR-013" and similar refer to research.md and spec.md. Read the cited section before starting a task; details are not repeated here.

## Read First

- **Do not enable the feature for users** (`EMAIL_IN_ENABLED = True` outside development) until US1, US2, US4, US6 and the cleanup tasks T083–T086 are done. Before then, refusals are only logged, attachments are refused, and expired data is not deleted.
- **Commits**: Each commit must pass lint and tests alone, so commit a story's tests together with the code that makes them pass. Use `/commit-message`.
- **Coverage**: `tools/test-backend --coverage` enforces full coverage of new files under `zerver/lib/`, `zerver/actions/`, `zerver/models/` and `zerver/worker/`.
- **Review**: Maintainers must review sender verification, the image fetcher, the migration and the API before merging (plan.md, Constitution Check). The PRD departures in the spec's Assumptions still need confirmation.

---

## Phase 1: Setup

**Purpose**: Dependencies and server settings, all off by default

- [ ] T001 Add `dkimpy`, `pyspf`, `authres` and `tldextract` to the `prod` dependency group in `pyproject.toml`, add their untyped modules to its `ignore_missing_imports` overrides, update `uv.lock`, bump the minor `PROVISION_VERSION` in `version.py`, and run `./tools/provision` (R2)
- [ ] T002 Add every setting in contracts/settings.md with its default to `zproject/default_settings.py`, and document those marked † in `zproject/prod_settings_template.py`
- [ ] T003 Pass `EMAIL_GATEWAY_MAX_MESSAGE_SIZE_MB` as `data_size_limit` to the controller in `run_smtp_server` in `zerver/lib/email_mirror_server.py`; the default must equal today's 32 MiB limit
- [ ] T004 [P] Add the new files that use "subject" in the email sense (`zerver/lib/email_in/content.py`, `zerver/lib/email_in/process.py`, `zerver/lib/email_in/notices.py`, `zerver/lib/email_in/verification.py`, `zerver/lib/test_email_in.py`, `zerver/tests/test_email_in.py`, `zerver/tests/test_email_in_verification.py`) to the existing email exemptions in `tools/linter_lib/custom_check.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, behavior-preserving refactors, address formats and sender verification

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models and migration

- [ ] T005 Create `ChannelInboundAddress` in `zerver/models/email_in.py` as defined in data-model.md: `ChannelInboundAddress.realm`, `ChannelInboundAddress.channel`, `ChannelInboundAddress.token`, `ChannelInboundAddress.external_senders_authorized_by`, `ChannelInboundAddress.date_created`, `ChannelInboundAddress.date_replaced`
- [ ] T006 Create `ChannelReplyAddress` in `zerver/models/email_in.py` as defined in data-model.md: `ChannelReplyAddress.realm`, `ChannelReplyAddress.user_profile`, `ChannelReplyAddress.message`, `ChannelReplyAddress.delivery_email`, `ChannelReplyAddress.token`, `ChannelReplyAddress.date_created`, `ChannelReplyAddress.expires_at`
- [ ] T007 Create `InboundEmail` in `zerver/models/email_in.py` as defined in data-model.md, with an `IntegerChoices` class for each enumerated field:
  - Receipt: `InboundEmail.received_at`, `InboundEmail.source`, `InboundEmail.peer_ip`, `InboundEmail.claimed_sender`, `InboundEmail.verified_sender`, `InboundEmail.verification_result`
  - Target: `InboundEmail.target_kind`, `InboundEmail.target_digest`, `InboundEmail.realm`, `InboundEmail.channel`, `InboundEmail.user_profile`, `InboundEmail.posted_message_id`
  - Outcome: `InboundEmail.status`, `InboundEmail.reason` (codes from the Notices table in contracts/smtp.md), `InboundEmail.dedupe_key`, `InboundEmail.notice_key`, `InboundEmail.notice_status`, `InboundEmail.processed_at`
  - Raw content: `InboundEmail.raw_content`, `InboundEmail.raw_content_delete_after`
- [ ] T008 [P] Add `email_in_enabled` and `email_in_accept_external_senders` in `zerver/models/streams.py` as defined in data-model.md `Stream.email_in_enabled` and `Stream.email_in_accept_external_senders`; leave them out of `API_FIELDS` until T036
- [ ] T009 [P] Add `email_in_enabled` and `email_in_catch_all_channel` in `zerver/models/realms.py` as defined in data-model.md `Realm.email_in_enabled` and `Realm.email_in_catch_all_channel`; leave them out of `property_types` until T037 and out of `MODERATION_OR_ANNOUNCEMENT_CHANNEL_SETTINGS` until T076
- [ ] T010 [P] Add `CHANNEL_INBOUND_EMAIL_ADDRESS_REPLACED` to `zerver/models/realm_audit_logs.py`, with the value given in data-model.md `AuditLogEventType`
- [ ] T011 Export the new models from `zerver/models/__init__.py` and generate one migration, `zerver/migrations/0819_email_in.py` (use the next free number), with database defaults so that no table is rewritten; confirm with `./manage.py sqlmigrate` (depends on T005–T010)
- [ ] T012 Exclude the three new tables in `zerver/lib/export.py`, reset both channel flags to `False` and remap the catch-all foreign key in `zerver/lib/import_realm.py`, and cover this in `zerver/tests/test_import_export.py`

### Refactors with no behavior change

`zerver/tests/test_email_mirror.py` must pass unmodified after each task.

- [ ] T013 Extract from `process_stream_message` and `construct_zulip_body` in `zerver/lib/email_mirror.py` reusable helpers that turn a subject into a topic (prefixes, unprintable characters, empty subject, `empty_topic_only` channels, over-long subject) and that clean and truncate a body around a preamble and postamble
- [ ] T014 [P] Add a subclass hook for image conversion to `ZulipMarkdownConverter` and `convert_html_to_markdown` in `zerver/lib/markdown/from_html.py`
- [ ] T015 [P] Add optional `in_reply_to` and `auto_submitted` arguments to `send_email`, and `auto_submitted` to `send_immediate_email` and `build_email`, in `zerver/lib/send_email.py`, preserving them through the `email_senders` queue; test in `zerver/tests/test_send_email.py`

### Addresses and verification

- [ ] T016 Create `zerver/lib/email_in/__init__.py` and `zerver/lib/email_in/addresses.py`: generate tokens, build channel and reply addresses, parse and classify a recipient, and compute the target digest, following R3 and contracts/smtp.md "Addresses". Include a predicate for addresses that resemble a channel, reply or existing generated address (FR-040)
- [ ] T017 Create shared test helpers in `zerver/lib/test_email_in.py`: a DKIM key generated at run time, signing through `dkim.sign`, an in-memory DNS fake (TXT, A, AAAA, MX, and a timeout mode), and helpers that run mail through `handle_RCPT` and `handle_DATA` and then the worker
- [ ] T018 [P] Write address tests in `zerver/tests/test_email_in.py`: `+` and `.` separators, letter case, anchoring, options such as `.show-sender` rejected, and a legacy address of a channel named "reply" or "channel" never classified as new-style
- [ ] T019 Write the adversarial suite in `zerver/tests/test_email_in_verification.py` (SC-004), confirming each case fails for the intended reason: every case in plan.md "Testing Strategy, Verification", each row of the R2 table, SPF from a trusted relay or a non-public peer, HELO-only SPF, strict DMARC alignment, repeated signed headers, a target only in Bcc, and a target in `To` written with `.` separators
- [ ] T020 Implement author parsing and domain authentication in `zerver/lib/email_in/verification.py`: exactly one `From`, SPF, DKIM, trusted `Authentication-Results`, and alignment (R2, R4 items 1–3). It takes raw bytes, uses an injectable DNS function, and must not access the database
- [ ] T021 Add replay checks and the final result type to `zerver/lib/email_in/verification.py` (R4 item 4): visible recipient, date window, repeated headers; distinguish verified, refused and temporary failure, with the values of data-model.md `InboundEmail.verification_result` (depends on T020; makes T019 pass)

**Checkpoint**: Nothing is reachable by users; all existing tests pass

---

## Phase 3: User Story 1 - Email a channel and appear as myself (Priority: P1) 🎯 MVP

**Goal**: Verified mail to a channel address is posted as its author, under the app's rules; forged mail is refused in the SMTP exchange.

**Independent Test**: With flags and a `ChannelInboundAddress` set by the test, send signed mail and check author, channel and topic; send forged, altered and repeated copies and check that nothing is posted, stored, fetched or emailed.

### Tests for User Story 1

- [ ] T022 [US1] Write SMTP tests in `zerver/tests/test_email_in.py` for every row of contracts/smtp.md "SMTP replies for new-style recipients", including byte-identical replies to unverified mail for valid, wrong-token, unknown and disabled targets (FR-007), an unverified failure not counting against the claimed person or organization (FR-042), and a slow DNS lookup not delaying a legacy recipient
- [ ] T023 [US1] Write posting tests in `zerver/tests/test_email_in.py`: acceptance scenarios 1–7 and these edge cases: Unicode look-alike domain, bot and placeholder accounts, author hidden by email visibility settings, several channel addresses, duplicate delivery, empty and over-long subject, topic-less channel, over-long and empty body, archived channel, deactivated organization, switch turned off between receipt and posting, automatic replies refused, `auto-generated` mail accepted, and a worker crash followed by redelivery posting once
- [ ] T024 [US1] Write the permission parity test in `zerver/tests/test_email_in.py` (SC-005): one table covering every channel permission setting and role, comparing `POST /messages` with email

### Implementation for User Story 1

- [ ] T025 [P] [US1] Create `zerver/actions/email_in.py` with a helper that returns a channel's `ChannelInboundAddress`, creating it if missing
- [ ] T026 [P] [US1] Implement body conversion in `zerver/lib/email_in/content.py` for plain text and HTML using the helpers from T013 and T014 (R11). Show each remote image as `(image: description)`. Until T051 and T052, refuse mail that has attachments or embedded images as `processing_error` rather than post it incomplete
- [ ] T027 [US1] Implement `zerver/lib/email_in/receive.py`, shared by SMTP and IMAP: sender and unverified-source limits as `RateLimitedObject` subclasses, the existing organization limit, duplicate detection, and an `InboundEmail` row stored together with its queue event through `queue_event_on_commit` (R6, R14). Record unverified mail without raw content; log source-limited mail to file only
- [ ] T028 [US1] Accept new-style recipients in `handle_RCPT` in `zerver/lib/email_mirror_server.py`: syntax check only, one per transaction, never mixed with legacy recipients, and only when `EMAIL_IN_ENABLED` is set (R3)
- [ ] T029 [US1] Override `handle_DATA` in `zerver/lib/email_mirror_server.py` for new-style recipients: verify `envelope.original_content` off the event loop with bounded concurrency and a 20-second deadline, call `receive.py`, and return the exact replies in contracts/smtp.md; legacy recipients keep the parent implementation (R1)
- [ ] T030 [US1] Implement `zerver/lib/email_in/process.py`: resolve the target and all three switches; refuse automatic replies and delivery reports using a shared classifier (R12, FR-038); match the account with the second ASCII comparison (R5); dry-run `check_message`; and raise refusals that carry a data-model.md `InboundEmail.reason` code
- [ ] T031 [US1] Add the final transaction to `zerver/lib/email_in/process.py`: lock the row, confirm it is `received`, repeat the switch and permission checks, send through `check_message` and `do_send_messages` marked as read by the sender, then record the outcome and clear raw content (R6, R8). Follow the transitions of data-model.md `InboundEmail.status`
- [ ] T032 [US1] Create the `email_in` queue worker in `zerver/worker/email_in.py` with a 30-second limit; exceptions and timeouts mark the row `failed` and set data-model.md `InboundEmail.raw_content_delete_after`, and no message content reaches `.errors` files or logs. Test in `zerver/tests/test_queue_worker.py`
- [ ] T033 [P] [US1] Register the `email_in` queue in `puppet/zulip/manifests/app_frontend_base.pp`, `scripts/lib/check_rabbitmq_queue.py`, `puppet/kandra/files/nagios4/conf.d/services.cfg` and the worker list in `docs/production/troubleshooting.md`

**Checkpoint**: Verified mail posts as its author. Demonstrable in development, but not ready for users (see "Read First")

---

## Phase 4: User Story 2 - Get, share and control a channel's address (Priority: P1)

**Goal**: Administrators turn email-in on and off, and replace an address; people who can post can copy it.

**Independent Test**: Enable, copy, replace and disable an address in channel settings, checking after each step that mail is accepted or refused.

### Tests for User Story 2

- [ ] T034 [US2] Write API tests in `zerver/tests/test_email_in.py`: each row of the access table in contracts/api.md for administrators, posting members, non-posting members, guests and users without channel access; enabling refused when the server, organization or gateway is off; nothing applied when one parameter in the request is invalid; the old token refused after replacement; the same address after disabling and re-enabling; and no address in any event or register payload
- [ ] T035 [P] [US2] Add audit log tests in `zerver/tests/test_audit_log.py` and event tests in `zerver/tests/test_events.py` for both channel flags, the organization switch and address replacement (FR-044)

### Backend for User Story 2

- [ ] T036 [US2] Expose both channel flags in `Stream.API_FIELDS` in `zerver/models/streams.py`, and in `zerver/lib/types.py`, `zerver/lib/streams.py`, `zerver/lib/subscription_info.py`, `zerver/lib/event_types.py` and `zerver/lib/event_schema.py`
- [ ] T037 [US2] Add `email_in_enabled` to `Realm.property_types` in `zerver/models/realms.py` and to `zerver/views/realm.py`, and add `server_email_in_enabled` and `realm_email_in_enabled` to the register response in `zerver/lib/events.py`; update `zerver/tests/test_realm.py` and `zerver/tests/test_home.py`
- [ ] T038 [US2] Add to `zerver/actions/email_in.py` the actions that change `email_in_enabled`, creating the address on first use, and that replace the token, each with audit log entries and, for the flag, a `stream` / `update` event (depends on T025, T036)
- [ ] T039 [US2] Accept `email_in_enabled` in `update_stream_backend` in `zerver/views/streams.py`, validating before anything is changed
- [ ] T040 [US2] Add `GET /streams/{stream_id}/inbound_email_address` and `POST /streams/{stream_id}/inbound_email_address/regenerate` to `zerver/views/streams.py` and `zproject/urls.py`, with the permissions in contracts/api.md (depends on T038)
- [ ] T041 [US2] Document T036–T040 in `zerver/openapi/zulip.yaml` with a `ZF-` changelog file from `tools/create-api-changelog`, following `.claude/rules/api-changelog.md`; pass `zerver.tests.test_openapi`

### Web app for User Story 2

- [ ] T042 [US2] Add the new fields to `web/src/state_data.ts` and `web/src/stream_types.ts`, add visibility and permission helpers to `web/src/stream_data.ts`, and handle live updates in `web/src/stream_events.ts`, `web/src/stream_ui_updates.ts` and `web/src/server_events_dispatch.js`; test in `web/tests/stream_data.test.cjs`, `web/tests/stream_events.test.cjs` and `web/tests/dispatch.test.cjs`
- [ ] T043 [US2] Add **Allow posting by email**, the address with **Copy address**, and **Replace address** with a confirmation to `web/templates/stream_settings/stream_settings.hbs` and `web/src/stream_edit.ts`, as specified in contracts/api.md "Web app". Fetch the address when settings open and after replacement, never from events
- [ ] T044 [US2] Add the organization email-in checkbox, hidden when `server_email_in_enabled` is false, to `web/templates/settings/organization_settings_admin.hbs`, `web/src/admin.ts`, `web/src/settings_org.ts` and `web/src/settings_components.ts`; test in `web/tests/settings_org.test.cjs`
- [ ] T045 [US2] Run `/visual-test` on both settings pages as quickstart.md "Interface check" describes, and fix what it finds in `web/templates/stream_settings/stream_settings.hbs`, `web/templates/settings/organization_settings_admin.hbs` and their styles in `web/styles/`

**Checkpoint**: US1 and US2 work together from the interface

---

## Phase 5: User Story 3 - Reply to a channel message by email (Priority: P2)

**Goal**: Replying to a channel notification email posts as its recipient in the message's current conversation.

**Independent Test**: Trigger a notification, reply as its recipient, then from another account and after expiry.

### Tests for User Story 3

- [ ] T046 [US3] Write reply tests in `zerver/tests/test_email_in.py`: acceptance scenarios 1–6, plus original message deleted, moved to a channel the user cannot post in or where email-in is off, changed email address, deactivated user, and quoted history removed
- [ ] T047 [P] [US3] Write address selection tests in `zerver/tests/test_message_notification_emails.py`: a new-style address only for channel messages with all three switches on, a different one for each notification email, today's address otherwise and for direct messages, and all other parts of the email unchanged (FR-020, FR-025)

### Implementation for User Story 3

- [ ] T048 [US3] Make `create_missed_message_address` in `zerver/lib/email_mirror.py` issue a `ChannelReplyAddress` when the conditions in R9 hold, setting data-model.md `ChannelReplyAddress.delivery_email` and `ChannelReplyAddress.expires_at`; adjust its caller in `zerver/lib/email_notifications.py` only if needed
- [ ] T049 [US3] Resolve reply targets in `zerver/lib/email_in/process.py` with every check in R9, reading the channel and topic from the message inside the final transaction. Use `reply_expired` and `original_deleted` only when the verified author is the notification's recipient, and `reply_wrong_sender` otherwise

**Checkpoint**: Two-way email works; legacy replies are unchanged

---

## Phase 6: User Story 4 - Attachments and images come through (Priority: P2)

**Goal**: Files and embedded images arrive intact; public remote images are stored safely without delaying the text.

**Independent Test**: Send an attachment, an embedded image, a public remote image and an internal remote image, and inspect each post and every request made.

### Tests for User Story 4

- [ ] T050 [US4] Write attachment and embedded image tests in `zerver/tests/test_email_in.py`: access limited to people who can see the message, embedded image with a plain-text body and without a filename, image only in quoted history dropped, attachments with no text, file size and quota limits refusing the whole email, links kept when a long body is truncated, nothing stored for a refused sender (FR-019), and uploads deleted when posting fails

### Attachments and embedded images

- [ ] T051 [US4] Collect attachments and embedded images, and place image Markdown, in `zerver/lib/email_in/content.py`, checking all sizes and the quota before storing anything (R11); remove the temporary refusal from T026
- [ ] T052 [US4] Store files in `zerver/lib/email_in/process.py` after the dry run and before the final transaction, owned as R11 specifies, and delete them if posting fails

### Remote images

- [ ] T053 [P] [US4] Write fetcher tests in `zerver/tests/test_email_in_images.py` (SC-006), using a local listener to prove no request arrives: every address class in R10, mixed public and private DNS answers, an address that changes between lookup and connection, redirects to internal hosts, credentials in URLs, other ports, slow, oversize, compressed and non-image responses, SVG, headers sent, and the operator allow list ignored when `CORPORATE_ENABLED` is set
- [ ] T054 [US4] Implement the pinned-address fetcher in `zerver/lib/email_in/remote_images.py`, going through `OutgoingSession` in `zerver/lib/outgoing_http.py`, with the limits and validation in R10. Verify that pinning, TLS host names and the Smokescreen proxy work together
- [ ] T055 [US4] Write tests in `zerver/tests/test_email_in_images.py` for replacing placeholders: text posted before any fetch, at most 10 images, failed images left as text, message edited or deleted meanwhile leaving no unused uploads, attachments claimed, and the message not marked as edited
- [ ] T056 [US4] Record each remote image's URL, description and placeholder position in `zerver/lib/email_in/content.py`, skipping images of 1×1 pixel or smaller, and queue one `email_in_images` event after commit in `zerver/lib/email_in/process.py`
- [ ] T057 [US4] Add an action to `zerver/actions/email_in.py` that locks the message, stops if its content changed, replaces the placeholders, claims the attachments and sends a rendering-only update (R10)
- [ ] T058 [US4] Handle `email_in_images` in `zerver/worker/embed_links.py`, fetching in parallel, and make `timer_expired` support events without `urls`; test the timeout in `zerver/tests/test_queue_worker.py` (depends on T054, T057)
- [ ] T059 [P] [US4] Update cached raw content when a `rendering_only` event changes `content` in `web/src/message_events.ts`, test it in `web/tests/message_events.test.cjs`, and document the behavior in `zerver/openapi/zulip.yaml` with a `ZF-` changelog file

**Checkpoint**: Email content arrives complete

---

## Phase 7: User Story 5 - External partners and automated systems (Priority: P2)

**Goal**: A channel can accept verified mail from people without accounts, clearly marked.

**Independent Test**: Enable external senders on one channel, then send from an address without an account to that channel and another.

### Tests for User Story 5

- [ ] T060 [US5] Write tests in `zerver/tests/test_email_in.py`: acceptance scenarios 1–5, every row of contracts/smtp.md "Account and target outcomes", an authorizer who is deactivated or cannot create the topic, a display name never shown as identity, and wildcard and group mentions that notify nobody, including in a channel small enough to be exempt from mention limits
- [ ] T061 [P] [US5] Write tests in `zerver/tests/test_channel_permissions.py`: changing the option requires both administering and posting, and sending `true` again makes the caller the authorizing user and is recorded in the audit log

### Implementation for User Story 5

- [ ] T062 [US5] Add an action for `email_in_accept_external_senders` to `zerver/actions/email_in.py` that sets data-model.md `ChannelInboundAddress.external_senders_authorized_by`, sends the event, and writes the audit entries described in data-model.md `AuditLogEventType`; accept the parameter in `zerver/views/streams.py`
- [ ] T063 [US5] Post external mail in `zerver/lib/email_in/process.py` as the Email Gateway bot, starting with the verified address, after checking the authorizing user both in the dry run and in the final transaction (R8)
- [ ] T064 [US5] Rewrite wildcard and group mentions to their silent form for external mail in `zerver/lib/email_in/content.py`, and refuse the email if the rendering result still contains any (R8)
- [ ] T065 [P] [US5] Document the parameter in `zerver/openapi/zulip.yaml` with a `ZF-` changelog file
- [ ] T066 [US5] Add **Accept email from people without an account**, with its disabled state and tooltip, to `web/templates/stream_settings/stream_settings.hbs`, `web/src/stream_edit.ts` and `web/src/stream_ui_updates.ts`; test in `web/tests/stream_data.test.cjs` and run `/visual-test`

**Checkpoint**: External mail works only where chosen

---

## Phase 8: User Story 6 - Know when a message was not delivered (Priority: P3)

**Goal**: Verified senders learn why their message was refused, without leaking anything.

**Independent Test**: Cause every refusal as a verified and as an unverified sender, and inspect all outgoing email and SMTP replies.

Required before the feature is enabled for users, despite its P3 priority.

### Tests for User Story 6

- [ ] T067 [US6] Write leak tests in `zerver/tests/test_email_in.py` (SC-007): for every reason code in contracts/smtp.md, assert on the whole of `mail.outbox` for a verified member with access, a member without access, a verified sender without an account, and an unverified sender. Assert that new reason codes without a case fail the test
- [ ] T068 [US6] Write notice behavior tests in `zerver/tests/test_email_in.py`: one notice for mail to several channels, 5 per hour per recipient, none for each kind of automatic mail in R12, headers, a 500-character excerpt of only the sender's own text, and gateway addresses removed from the subject and excerpt

### Implementation for User Story 6

- [ ] T069 [P] [US6] Create `templates/zerver/emails/email_in_notice.subject.txt`, `templates/zerver/emails/email_in_notice.txt` and `templates/zerver/emails/email_in_notice.html`, following existing email templates
- [ ] T070 [US6] Implement `zerver/lib/email_in/notices.py`: the text for each reason, when to name the channel, the excerpt, the per-recipient limit, and claiming data-model.md `InboundEmail.notice_key` before sending through `send_email`; omit the organization for senders without an account (R12) (depends on T015, T069)
- [ ] T071 [US6] Send notices from `zerver/lib/email_in/process.py` for refusals and from `zerver/worker/email_in.py` for processing errors, after the outcome is committed and before the text needed for the excerpt is lost; record data-model.md `InboundEmail.notice_status`

**Checkpoint**: No refusal is silent for verified senders, and nothing goes to unverified addresses

---

## Phase 9: User Story 7 - Find misaddressed mail (Priority: P3)

**Goal**: Members' mail to an unrecognized gateway address is collected in a private channel the administrator chose.

**Independent Test**: Set a catch-all, then send to an unrecognized address as a member and as an outsider.

### Tests for User Story 7

- [ ] T072 [US7] Write routing tests in `zerver/tests/test_email_in.py`: acceptance scenarios 1–4, legacy-looking and reserved-word addresses never routed, `postmaster` unchanged, a second organization on the default host stopping routing, a channel made public or archived after being chosen, no remote image fetch or link preview, no mention notifications, and the `caught` notice
- [ ] T073 [P] [US7] Write setting tests in `zerver/tests/test_realm.py`, `zerver/tests/test_events.py`, `zerver/tests/test_audit_log.py` and `zerver/tests/test_subs.py`: administrators only, private and active channels only, `-1` to clear, and cleared with an event when the channel is archived

### Implementation for User Story 7

- [ ] T074 [US7] Decide which organization owns a gateway host in `zerver/lib/email_in/addresses.py`, using `EMAIL_IN_REALM_HOSTS` or the single-organization rule (R13)
- [ ] T075 [US7] Accept catch-all candidates at RCPT in `zerver/lib/email_mirror_server.py` only when the host's organization has a catch-all, and otherwise return today's `550 5.1.1`; apply the same verification and one-recipient rule
- [ ] T076 [US7] Add `email_in_catch_all_channel` to `MODERATION_OR_ANNOUNCEMENT_CHANNEL_SETTINGS` in `zerver/models/realms.py`, and add its setter in `zerver/actions/realm_settings.py`, `email_in_catch_all_channel_id` in `zerver/views/realm.py`, and `realm_email_in_catch_all_channel_id` in `zerver/lib/events.py`, `zerver/lib/event_types.py` and `zerver/lib/event_schema.py`
- [ ] T077 [US7] Post catch-all mail in `zerver/lib/email_in/process.py` as the Email Gateway bot with the sender and address used, for verified active members only, checking again in the final transaction that the channel is private and active. Use `no_previews=True`, silent mentions from T064 and the `caught` notice from T070
- [ ] T078 [P] [US7] Document the setting in `zerver/openapi/zulip.yaml` with a `ZF-` changelog file
- [ ] T079 [US7] Add the catch-all dropdown, listing only private channels, to `web/templates/settings/organization_settings_admin.hbs`, `web/src/admin.ts`, `web/src/settings_org.ts`, `web/src/settings_components.ts`, `web/src/state_data.ts` and `web/src/server_events_dispatch.js`, and warn when archiving that channel in `web/src/stream_edit.ts` and `web/templates/confirm_dialog/confirm_deactivate_stream.hbs`; test in `web/tests/dispatch.test.cjs` and `web/tests/settings_org.test.cjs`, and run `/visual-test`

**Checkpoint**: All user stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

### Polled mailboxes (R16)

- [ ] T080 Write polling tests in `zerver/tests/test_email_in.py`: DKIM-verified mail posted, SPF accepted only from a trusted `Authentication-Results` header, unverified mail dropped and logged with no email sent, mail left in the mailbox after a temporary failure and removed once too old, several targets, and legacy recipients unchanged
- [ ] T081 Make `get_imap_messages` in `zerver/management/commands/email_mirror.py` yield raw bytes, and delete a message only after it has been handled, with no change for legacy mail
- [ ] T082 Route new-style and catch-all recipients found in `To` and `Cc` to `zerver/lib/email_in/receive.py` from `zerver/management/commands/email_mirror.py` (depends on T081)

### Retention and recovery (R15); required before production use

- [ ] T083 Write tests in `zerver/tests/test_management_commands.py`: raw content deleted on time, retention of `0` keeping none, log retention never under 9 days, reply addresses deleted 90 days after expiry, rows stuck in `received` queued again, and a retried failure posted once
- [ ] T084 [P] Create `zerver/management/commands/clean_up_inbound_email.py`, applying data-model.md `InboundEmail.raw_content_delete_after` and the retention settings
- [ ] T085 [P] Create `zerver/management/commands/retry_inbound_email.py` with an optional `--id`
- [ ] T086 Schedule `clean_up_inbound_email` hourly in `puppet/zulip/manifests/app_frontend_once.pp` (depends on T084)

### Documentation (FR-046)

- [ ] T087 [P] Update `starlight_help/src/content/docs/message-a-channel-by-email.mdx` following `docs/documentation/helpcenter.md`: enabling, copying and replacing addresses, external senders, catch-all, what is posted, and what to do when a domain cannot be verified; keep the existing generated address instructions. Point the help URL in the fixed SMTP refusal text here
- [ ] T088 [P] Update `starlight_help/src/content/docs/using-zulip-via-email.mdx` and its copy `templates/zerver/integrations/email.md` for reply behavior: same address, 90-day limit
- [ ] T089 [P] Update `docs/production/email-gateway.md`: enabling the feature, how verification works, all settings and commands, and every operator caution in plan.md "Risks and Known Limits" and contracts/settings.md, with trusted relays shown prominently and a note that database backups may contain raw mail

### Final verification

- [ ] T090 Confirm SC-011: `zerver/tests/test_email_mirror.py` passes unmodified, and also with `EMAIL_IN_ENABLED=True`; add a subclass or override that keeps the second run in the suite in `zerver/tests/test_email_in.py`
- [ ] T091 Add a test to `zerver/tests/test_email_in.py` that every outcome leaves a complete record (SC-010) and that no token, subject or body text appears in logs, audit entries or `InboundEmail` columns other than `raw_content` (FR-043)
- [ ] T092 Run all automated checks in `specs/001-email-in-channel-posting/quickstart.md`, and `./tools/test-backend --coverage` for the new files
- [ ] T093 Carry out scenarios 1–15 in `specs/001-email-in-channel-posting/quickstart.md`, and report any that could not be run
- [ ] T094 Run the `/self-review` checklist (`.claude/skills/self-review/SKILL.md`) over the whole branch

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2 (P1)
                              ├─► US3 (P2)
                              ├─► US4 (P2)
                              ├─► US5 (P2)   interface tasks also need US2
                              ├─► US6 (P3)
                              ├─► US7 (P3)   needs T064 (US5) and T070 (US6)
                              └─► Polling, retention
All stories ─► Documentation ─► Final verification
```

- **US1** needs only the Foundational phase. Every later story uses its pipeline.
- **US2** backend and interface (T036–T044) need only T025 from US1; its tests that send mail need all of US1.
- **US3** and **US4** depend only on US1 and can be tested by setting flags directly.
- **US5**: T062 needs T036 and T038; T066 needs T043.
- **US6** depends only on US1. Reasons raised by later stories are covered by T067, which fails for any reason without a case.
- **US7** depends on US5 for silent mentions and on US6 for the sender's notice.

This differs from plan.md "Delivery Order" in two ways: posting comes before the settings API, and each story includes its own interface. Both follow from grouping by story, and neither exposes unfinished work, because the server switch is off.

### Within each story

Write tests first and see them fail, then implement, and commit them together. `zerver/tests/test_email_in.py`, `zerver/lib/email_in/process.py`, `zerver/openapi/zulip.yaml` and `web/src/stream_edit.ts` are shared by several stories, so coordinate edits to them when stories run in parallel.

---

## Parallel Examples

```text
Foundational:  T008, T009, T010                 (separate model files)
               T014, T015                       (separate refactors)
US1:           T025, T026, T033                 (action, content, deployment)
US2:           T035 with T034                   (separate test files)
US3:           T047 with T046                   (separate test files)
US4:           T053 with T051; T059             (fetcher tests, content, web app)
US5:           T061 with T060; T065
US6:           T069 with T067
US7:           T073 with T072; T078
Polish:        T084, T085; T087, T088, T089     (commands; documentation)
```

After US1, one person each can take US2, US3, US4 and US6.

---

## Implementation Strategy

### MVP

1. Complete Setup, Foundational and US1.
2. **Stop and validate**: run the verification suite and quickstart.md scenarios 2–5, setting flags in the shell. This is the riskiest part, so ask for security review now.
3. Add US2 so that it can be used from the interface.

### Incremental delivery

1. **Internal demonstration**: US1 and US2.
2. **First release to design partners**: add US4, US6, and retention (T083–T086).
3. **Complete participation**: add US3 and US5.
4. **Remaining**: US7, polled mailboxes, documentation, final verification.

Update the documentation for whatever is released at each step.

If the feature must be withdrawn, set `EMAIL_IN_ENABLED = False`; no data migration is needed.
