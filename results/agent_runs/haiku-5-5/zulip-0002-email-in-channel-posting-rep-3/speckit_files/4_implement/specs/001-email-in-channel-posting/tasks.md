# Tasks: Email-In Channel Posting

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md's Testing section and its per-commit plan require tests with each change, and AGENTS.md requires tests for all server changes. Each test task names the test module it adds to.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Decisions recorded during task generation** (no reviewer was available):

- D-T1: Shared pieces that every story needs (settings, schema, sender authentication, audit, bounce module, EMAIL_IN_ENABLED gate, SMTP header stripping) are in Foundational, not in a story phase.
- D-T2: The 2-minute and 98% success targets are verified by quickstart.md, not by separate tasks.
- D-T3: The one-row-per-channel constraint change (data-model.md Migration plan step 3) is deferred behind a WG confirmation task, because data-model.md says to confirm before dropping `unique_together`. Everything else proceeds without it.
- D-T4: Empty subject uses the existing fallback constant `EMPTY_TOPIC_FALLBACK_NAME` (`zerver/models/messages.py`, value "general chat") as the realm default topic. Task T002 records this in research.md.
- D-T5: Email-specific body-length rejection is added in `zerver/lib/email_mirror.py`. The shared `normalize_body` in `zerver/lib/message.py` is not changed, so in-app behavior does not change.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US5)
- File paths are repository-relative

## Path Conventions

Django server (`zerver/`, `zproject/`), SMTP ingress and queue workers (`zerver/lib/email_mirror*.py`, `zerver/worker/`), channel settings web UI (`web/src/`, `web/tests/`), docs (`docs/`, `starlight_help/`).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server switches and the decision that the rest of the work depends on.

- [ ] T001 Add the email-in server settings to `zproject/default_settings.py`: `EMAIL_IN_ENABLED` (False), `EMAIL_IN_TRUSTED_AUTHSERV_IDS` (empty list, so attribution fails closed), `EMAIL_IN_CATCH_ALL_CHANNEL` (None), `EMAIL_IN_TRUSTED_IMAGE_HOSTS` (empty list), `EMAIL_IN_RATE_LIMIT_PER_SENDER_PER_HOUR` (20), `EMAIL_IN_REMOTE_IMAGE_MAX_PER_MESSAGE` (20). Defaults come from `data-model.md` "Server switches" (§9), "Sender-authentication trust" (§8), "Trusted Image Host" (§7), and "Catch-All Setting" (§6).
- [ ] T002 Confirm the realm default topic for empty subjects (FR-014) by checking `EMPTY_TOPIC_FALLBACK_NAME` in `zerver/models/messages.py`, and record the result in `specs/001-email-in-channel-posting/research.md` under "Unresolved" item 5. Use this constant for the empty-subject topic in T022.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, sender authentication, audit, bounce module, and the master switch. Every user story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T003 Add `email_in_enabled` (BooleanField, default False) to `ChannelEmailAddress` in `zerver/models/streams.py`, with an additive migration in `zerver/migrations/`. Constrained field: `data-model.md` `ChannelEmailAddress.email_in_enabled` (default False, FR-004). Commit separately from T004 and T005.
- [ ] T004 Create the `InboundEmailAudit` model in new module `zerver/models/inbound_email.py` (register it in `zerver/models/__init__.py`), with the fields in `data-model.md` §3, and a migration. Constrained fields: `data-model.md` `InboundEmailAudit.kind` (`channel_post`, `reply`, `catch_all`, `bounce`), `InboundEmailAudit.outcome` (`posted`, `bounced`, `dropped_auth`, `dropped_automatic`), `InboundEmailAudit.sender_auth_result` (`pass`, `fail`, `missing`, `untrusted`), `InboundEmailAudit.reason` (short code from `contracts/bounce-reasons.md`, not free text), `InboundEmailAudit.timestamp` (db_index). `realm`, `resolved_user`, and `target_channel` are nullable as stated in `data-model.md` §3. Use a `TextChoices` enum for each enum value (no migration-time check constraint), and check the choices against the migration in the test. Commit separately.
- [ ] T005 Create the `InboundEmailRaw` model in `zerver/models/inbound_email.py` per `data-model.md` §4 (`received_at` with db_index, file-store path, nullable FK to `InboundEmailAudit`), with a migration. Constrained field: `data-model.md` `InboundEmailRaw.received_at` (db_index, used by the retention job in T083). Commit separately.
- [ ] T006 [P] Create `zerver/lib/email_inbound_audit.py` with a single helper that writes one `InboundEmailAudit` row per inbound outcome. It takes the sender address, auth result, resolved user, target channel, kind, outcome, and reason code. It must never store message bodies (`data-model.md` §3 note; A19). Test: `zerver/tests/test_email_mirror.py`.
- [ ] T007 [P] Create `zerver/lib/email_inbound_auth.py`. It parses `Authentication-Results` (RFC 8601) and applies the acceptance rule in `contracts/sender-authentication.md`: the `authserv-id` must be in `EMAIL_IN_TRUSTED_AUTHSERV_IDS`, `dmarc=pass` with `header.from` aligned, or `dkim=pass` with `header.d` aligned, and exactly one From address. It returns `pass`, `fail`, `missing`, or `untrusted`. An empty allowlist fails closed (`research.md` Decision 1; FR-007). Constrained field: `data-model.md` §8 `EMAIL_IN_TRUSTED_AUTHSERV_IDS`.
- [ ] T008 [P] Create `zerver/tests/test_email_inbound_auth.py` for T007. Cover: untrusted `authserv-id` ignored, header missing, `dmarc=fail`, `dkim=pass` aligned and unaligned, multiple From addresses, empty allowlist, and multiple `Authentication-Results` headers.
- [ ] T009 [P] Create `zerver/lib/email_inbound_bounce.py` that sends a bounce through the existing outbound email path. It states the reason code's text from `contracts/bounce-reasons.md`, quotes the original subject and body with a documented truncation bound, never includes attachments (FR-035), and names the channel only when the sender can access it (FR-034). It never sends to a sender whose auth result is not `pass` (FR-008, A2). Use the bounce reason codes from `contracts/bounce-reasons.md` verbatim.
- [ ] T010 [P] Add bounce tests to `zerver/tests/test_email_mirror.py` for T009: subject and body quoted, body truncated at the bound, no attachment in the bounce, channel name present only for a sender who can access the channel, and no bounce for an unauthenticated sender.
- [ ] T011 Strip `Authentication-Results` headers supplied by untrusted peers at the SMTP ingress, in `ZulipMessageHandler.handle_message` in `zerver/lib/email_mirror_server.py`, before the message is queued (`contracts/sender-authentication.md` "Ingress requirement"; `research.md` Decision 1). Test in `zerver/tests/test_email_mirror.py`: a forged header from an untrusted peer does not reach the queued message.
- [ ] T012 Gate inbound processing on `EMAIL_IN_ENABLED` (FR-006). When it is off, `validate_to_address` in `zerver/lib/email_mirror.py` and `handle_RCPT` in `zerver/lib/email_mirror_server.py` reject the address, and the worker does not post. Test in `zerver/tests/test_email_mirror.py`.

**Checkpoint**: Foundation ready. Schema, authentication, audit, bounce, and the master switch are in place.

---

## Phase 3: User Story 1 - Post to a channel by email as yourself (Priority: P1) 🎯 MVP

**Goal**: An email from an authenticated, permitted realm member to a channel address posts as that member, in a topic from the subject.

**Independent Test**: With `EMAIL_IN_ENABLED` on and the channel's email-in enabled (or the test fixture's default), a realm member's authenticated email with a subject and body posts as that member in the topic from the subject. The same email from a user who cannot post produces no post and a bounce.

### Tests for User Story 1

- [ ] T013 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: an authenticated email from a subscribed member posts as that member, not the gateway bot, in the topic derived from the subject, with the body converted to Markdown (FR-011, FR-014; spec US1 scenario 1).
- [ ] T014 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: an empty subject posts to the topic named by `EMPTY_TOPIC_FALLBACK_NAME` (T002) (FR-014; spec US1 scenario 2).
- [ ] T015 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: no matching account gives a `no_account` bounce; more than one active match gives a `multiple_accounts` bounce; a bot, a deactivated account, and an account in another realm each count as no match (FR-009, FR-010; `contracts/bounce-reasons.md`).
- [ ] T016 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: a failing, missing, or untrusted auth result produces no post under any identity, no bounce to the From address, and an audit row with `outcome=dropped_auth` (FR-007, FR-008, SC-003; `data-model.md` `InboundEmailAudit.outcome`).
- [ ] T017 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: for a private channel, a subscriber's email posts; a realm member who is not subscribed gets a `not_permitted` bounce that does not name the channel. A guest and a member blocked by the realm posting policy are refused the same way as in-app (FR-012, FR-034; spec US1 scenarios 3–4).
- [ ] T018 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: an email to an archived or deactivated channel posts nothing and gets a `channel_inactive` bounce (FR-013).
- [ ] T019 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: every outcome writes one `InboundEmailAudit` row with sender address, resolved user, target channel, outcome, and timestamp (FR-038, SC-009). `kind` is `channel_post` for this story (`data-model.md` `InboundEmailAudit.kind`).

### Implementation for User Story 1

- [ ] T020 [US1] Add the From-to-user match in `zerver/lib/email_mirror.py`: find the active, non-bot, non-mirror-dummy `UserProfile` in the channel's own realm only, and return zero, one, or many matches (FR-009, FR-010; `contracts/sender-authentication.md` "Identity match").
- [ ] T021 [US1] Change attribution in `zerver/lib/email_mirror.py` (`send_zulip`, `check_access_for_channel_email_address`, `process_stream_message`): post as the matched user (not `email_gateway=True` with the channel address's `sender`). Use the same in-app send authorization that the web and API paths use, without duplicating its checks (FR-011, FR-012; `research.md` "Current attribution"). Under Decision 7, the old gateway-bot path must not run once `EMAIL_IN_ENABLED` is on.
- [ ] T022 [US1] Derive the topic in `zerver/lib/email_mirror.py` with `strip_from_subject` and `MAX_TOPIC_NAME_LENGTH`, falling back to `EMPTY_TOPIC_FALLBACK_NAME` when the result is empty (FR-014; T002).
- [ ] T023 [US1] Reject posts to archived or deactivated channels in `process_stream_message` (`zerver/lib/email_mirror.py`), with a `channel_inactive` bounce from T009 (FR-013).
- [ ] T024 [US1] Make `process_stream_message` post at most one message per email (FR-016), and write the outcome through `zerver/lib/email_inbound_audit.py` (T006) and the bounce module (T009) for every path (FR-038).

**Checkpoint**: User Story 1 works on its own. Authenticated members post as themselves. Unauthenticated, unmatched, and unpermitted mail is refused as specified.

---

## Phase 4: User Story 2 - Reply to any channel message by email (Priority: P1)

**Goal**: A reply to any channel notification email lands in that message's topic, from the account that received the notification.

**Independent Test**: A user receives a notification for a message in topic "Launch", replies from the same account weeks later, and the reply posts in "Launch" as that user. A reply from any other account is bounced.

### Tests for User Story 2

- [ ] T025 [P] [US2] Test in `zerver/tests/test_message_notification_emails.py`: every channel message email notification has a `Reply-To` of `reply+<token>@<gateway_host>`, not only missed-message notifications (FR-017; `contracts/inbound-address-format.md`).
- [ ] T026 [P] [US2] Test in `zerver/tests/test_message_notification_emails.py`: each notification gets a new random token; the token contains no user, message, channel, or topic data; the server resolves it only through `MissedMessageEmailAddress`. Constrained field: `data-model.md` `MissedMessageEmailAddress.email_token` (unique, unguessable) (FR-018).
- [ ] T027 [P] [US2] Test in `zerver/tests/test_email_mirror.py`: a reply from the issuing account, 60 days after the notification and while still active with channel access, posts into the referenced message's topic as that user (FR-019, FR-021; SC-004).
- [ ] T028 [P] [US2] Test in `zerver/tests/test_email_mirror.py`: a reply from another account (a forwarded notification) gets a `reply_wrong_account` bounce and posts nothing (FR-020; SC-005).
- [ ] T029 [P] [US2] Test in `zerver/tests/test_email_mirror.py`: a reply from a deactivated user, from a user who lost channel access, or to an archived channel gets a `reply_no_access` bounce and posts nothing (FR-021).
- [ ] T030 [P] [US2] Test in `zerver/tests/test_email_mirror.py`: an unknown or malformed reply token gets a `reply_invalid` bounce and posts nothing (`contracts/bounce-reasons.md`).

### Implementation for User Story 2

- [ ] T031 [US2] Route `reply+<token>@<gateway_host>` addresses in `validate_to_address` and the helpers in `zerver/lib/email_mirror.py` and `zerver/lib/email_mirror_helpers.py` (`contracts/inbound-address-format.md`).
- [ ] T032 [US2] Create a `MissedMessageEmailAddress` row for every channel message email notification, and set the `Reply-To` to it, in `zerver/lib/email_notifications.py`. Today the row is created only for missed messages through `create_missed_message_address` in `zerver/lib/email_mirror.py` (FR-017; `research.md` Decision 2). Constrained field: `data-model.md` `MissedMessageEmailAddress.email_token`.
- [ ] T033 [US2] In `process_missed_message` (`zerver/lib/email_mirror.py`), require that the account authenticated by T007 is the `user_profile` the token was issued to. Bounce with `reply_wrong_account` otherwise. Keep `times_used` counting accepted replies (FR-020; `data-model.md` §2).
- [ ] T034 [US2] In `process_missed_message`, check at reply time that the user is active, still a realm member, still has channel access, and the channel is not archived. Bounce with `reply_no_access` otherwise (FR-021, FR-019; A9).
- [ ] T035 [US2] Run `git grep` across the repository for any deletion of `MissedMessageEmailAddress` rows (scheduled jobs, actions, management commands, data import). Record the result in `specs/001-email-in-channel-posting/research.md` under "Decision 2" (`plan.md` open risk; FR-019).

**Checkpoint**: User Stories 1 and 2 both work. Replies post into the correct topic only from the issuing account.

---

## Phase 5: User Story 3 - Attachments and images come through (Priority: P2)

**Goal**: Attachments, inline `cid:` images, and remote images are carried into the message through the existing upload and thumbnail pipelines. Remote fetches are restricted and run in a background worker.

**Independent Test**: An email with a PDF, a `cid:` image, and a remote image on an allowed internal host posts; all three are available, and the images render as thumbnails.

### Tests for User Story 3

- [ ] T036 [P] [US3] Test in `zerver/tests/test_email_mirror.py`: a PDF under the realm upload limit is stored through `upload_message_attachment` and linked in the message (FR-024; spec US3 scenario 1).
- [ ] T037 [P] [US3] Test in `zerver/tests/test_email_mirror.py`: a `cid:` inline image is stored and rendered inline as a thumbnail (FR-025; spec US3 scenario 2).
- [ ] T038 [P] [US3] Test in `zerver/tests/test_email_remote_images.py` (new): loopback, link-local (169.254.169.254), private (10/8, 172.16/12, 192.168/16), IPv4-mapped IPv6 loopback, and unspecified addresses are not connected to unless the host is in `EMAIL_IN_TRUSTED_IMAGE_HOSTS`. The test records connection attempts and asserts none were made (FR-027; SC-007).
- [ ] T039 [P] [US3] Test in `zerver/tests/test_email_remote_images.py`: no cookies or credentials are sent; at most 3 redirects; a redirect to a private address is refused; time and byte limits are enforced; non-image content is refused (FR-028).
- [ ] T040 [P] [US3] Test in `zerver/tests/test_email_remote_images.py`: the fetcher connects to the address it checked, with the original host in Host/SNI, even if DNS would return a different address on a second lookup (DNS rebinding; `research.md` Decision 3).
- [ ] T041 [P] [US3] Test in `zerver/tests/test_email_remote_images.py` and `zerver/tests/test_email_mirror.py`: a failed remote fetch leaves the message posted with a visible note that includes the original link text, with no retry (FR-029; A12).
- [ ] T042 [P] [US3] Test in `zerver/tests/test_email_mirror.py` and `zerver/tests/test_queue_worker.py`: SMTP acceptance never fetches a remote image; the fetch happens only in the `email_mirror_remote_images` worker (FR-030).
- [ ] T043 [P] [US3] Test in `zerver/tests/test_email_remote_images.py`: at most `EMAIL_IN_REMOTE_IMAGE_MAX_PER_MESSAGE` remote images are fetched per message; the rest get the visible note (`data-model.md` §9; `plan.md` Scale/Scope).
- [ ] T044 [P] [US3] Test in `zerver/tests/test_email_mirror.py`: an attachment over the realm upload limit posts nothing, uploads nothing (no orphaned files), and gets an `attachment_too_large` bounce (FR-031; `research.md` Decision 4).
- [ ] T045 [P] [US3] Test in `zerver/tests/test_email_mirror.py`: empty, duplicate, and unusual attachment names get a safe generated name and stay downloadable (spec edge case).

### Implementation for User Story 3

- [ ] T046 [US3] In `zerver/lib/email_mirror.py` (`extract_and_upload_attachments`), check every attachment's size against the realm upload limit before any upload, then call `upload_message_attachment` in `zerver/lib/upload/__init__.py` (FR-024, FR-031).
- [ ] T047 [US3] In `zerver/lib/email_mirror.py` (`construct_zulip_body`), resolve `cid:` references to uploaded parts and reference them inline so they render as thumbnails through `rewrite_thumbnailed_images` in `zerver/lib/thumbnail.py` (FR-025).
- [ ] T048 [US3] In `zerver/lib/email_mirror.py`, replace each remote `<img>` with a placeholder in the body and record its URL for the worker, so the posted message never links to the sender's server (FR-026, FR-030; A11).
- [ ] T049 [US3] Create `zerver/lib/email_remote_images.py`: a restricted fetcher that resolves the host once, checks every resolved address against loopback, link-local, private, and unspecified ranges unless the host is in `EMAIL_IN_TRUSTED_IMAGE_HOSTS` (constrained field: `data-model.md` §7), connects to the checked address with the original Host/SNI, sends no cookies or credentials, follows at most 3 redirects and re-checks each, enforces a timeout and byte limit, and accepts only image content that decodes (FR-027, FR-028; `research.md` Decision 3).
- [ ] T050 [US3] Create the worker `zerver/worker/email_remote_images.py` with queue `email_mirror_remote_images`, declared the same way `zerver/worker/email_mirror.py` declares its queue. It fetches through T049, stores through the upload path, thumbnails through `rewrite_thumbnailed_images`, and replaces the placeholder with a visible note when a fetch fails (FR-026, FR-029, FR-030).
- [ ] T051 [US3] Enforce the per-message cap `EMAIL_IN_REMOTE_IMAGE_MAX_PER_MESSAGE` in the worker from T050 (`data-model.md` §9).
- [ ] T052 [US3] In `zerver/lib/email_mirror.py`, generate a safe storage name for empty, duplicate, or unusual attachment filenames (spec edge case).

**Checkpoint**: User Story 3 works on its own. Attachments and images render from the server's own copies, and internal hosts are never contacted unless allowlisted.

---

## Phase 6: User Story 4 - Admin sees, shares, and controls channel addresses (Priority: P2)

**Goal**: Admins see, copy, enable or disable, and rotate each channel's inbound address. Private channel addresses are hidden from non-subscribers.

**Independent Test**: An admin enables email-in, copies the address, confirms a post, disables email-in and confirms a bounce, then rotates the address and confirms the old one bounces.

### Tests for User Story 4

- [ ] T053 [P] [US4] Test in `zerver/tests/test_channel_fetch.py` (the existing channel email-address tests): the address and its `inbound_email_address_active` flag are returned to admins and to subscribers; a private channel's address is hidden from non-subscribers, and an unknown or invisible channel returns 404 (FR-002, FR-003; `contracts/channel-email-settings-api.md`).
- [ ] T054 [P] [US4] Test in `zerver/tests/test_channel_fetch.py`: only realm administrators can enable or disable email-in (403 otherwise); the request fails with 400 when `EMAIL_IN_ENABLED` is off; `inbound_email_address_active` is false while disabled (FR-004, FR-006; `contracts/channel-email-settings-api.md`).
- [ ] T055 [P] [US4] Test in `zerver/tests/test_email_mirror.py` and `zerver/tests/test_channel_fetch.py`: after rotation, the old address bounces with `address_rotated` and posts nothing, the new address posts, and a `RealmAuditLog` entry records the rotation (FR-005; `contracts/bounce-reasons.md`).
- [ ] T056 [P] [US4] Test in `zerver/tests/test_email_mirror.py`: mail to a disabled channel gets an `email_in_disabled` bounce; the channel name appears only if the sender can access the channel (FR-034; spec US4 scenario 3).

### Implementation for User Story 4

- [ ] T057 [US4] Implement token rotation in `zerver/lib/email_mirror_helpers.py` and `zerver/models/streams.py`: generate a new token with `generate_email_token_for_stream` and make the old token unresolvable for `decode_stream_email_address` (FR-005). Constrained field: `data-model.md` `ChannelEmailAddress.email_token` (unique, 32 chars).
- [ ] T058 [US4] Return `email_in_enabled`, `inbound_email_address`, and `inbound_email_address_active` from `get_stream_email_address` in `zerver/views/streams.py`, with visibility checked on the server (`contracts/channel-email-settings-api.md` "Read"). Constrained field: `data-model.md` `ChannelEmailAddress.email_in_enabled`.
- [ ] T059 [US4] Add the enable, disable, and rotate operations in `zerver/views/streams.py`, with routes in `zproject/urls.py`. Admin-only. Rotation writes a `RealmAuditLog` entry (`contracts/channel-email-settings-api.md` "Write").
- [ ] T060 [US4] In `validate_to_address` and `process_stream_message` (`zerver/lib/email_mirror.py`), bounce with `email_in_disabled` when the channel's `email_in_enabled` is False, and with `address_rotated` for an old token (`contracts/inbound-address-format.md` routing rule 3).
- [ ] T061 [US4] **Deferred (see D-T3)**: change `ChannelEmailAddress.unique_together` to one active row per channel. Do this only after the WG confirms it (`research.md` Unresolved item 3; `data-model.md` Migration plan step 2), and first verify there are no duplicate rows per channel. Commit separately.
- [ ] T062 [US4] Document the new fields and the enable, disable, and rotate endpoints in `zerver/openapi/zulip.yaml`, with double-entry `x-changelog` entries (`.claude/rules/api-changelog.md`; `docs/processes/api-design.md`). Changes are additive.
- [ ] T063 [US4] Update the channel settings UI in `web/src/stream_edit.ts`: show the address and whether it is active, offer copy, an enable toggle for admins, and a replace-address action. Hide the address for non-subscribers of private channels (FR-002, FR-003, FR-004, FR-005).
- [ ] T064 [US4] Add node tests to `web/tests/stream_edit.test.cjs` for T063: the address hidden for non-subscribers, the toggle shown only to admins, and the inactive state.

**Checkpoint**: User Story 4 works on its own. Admins control each channel's address, and the old address stops working on rotation.

---

## Phase 7: User Story 5 - Bounces explain failures and nothing is silently lost (Priority: P2)

**Goal**: Every rejected email gets a bounce that states the reason, except failed authentication and automatic mail. Unknown addresses go to the catch-all channel when one is configured.

**Independent Test**: An email to a non-existent channel address from an authenticated sender gets an `unknown_address` bounce quoting the subject and body. With the catch-all on, a permitted user's mail to an unknown address posts to the catch-all channel.

### Tests for User Story 5

- [ ] T065 [P] [US5] Test in `zerver/tests/test_email_mirror.py`: an authenticated email to an unknown address gets an `unknown_address` bounce quoting the subject and body (FR-034; spec US5 scenario 1).
- [ ] T066 [P] [US5] Test in `zerver/tests/test_email_mirror.py`: with `EMAIL_IN_CATCH_ALL_CHANNEL` set, a permitted user's mail to an unknown gateway address posts to that channel as the user, with `kind=catch_all` in the audit row. The same auth, account, and permission checks apply, so an unauthenticated or unpermitted sender gets no post (FR-036; A16).
- [ ] T067 [P] [US5] Test in `zerver/tests/test_email_mirror.py`: with no catch-all configured, mail to an unknown address gets an `unknown_address` bounce (FR-037).
- [ ] T068 [P] [US5] Test in `zerver/tests/test_email_mirror.py`: a body over `MAX_MESSAGE_LENGTH` posts nothing, is not truncated, and gets a `too_large_body` bounce that states the maximum (FR-031; `research.md` Decision 5).
- [ ] T069 [P] [US5] Test in `zerver/tests/test_email_mirror.py`: an email addressed to two channel addresses posts nothing and gets a `multiple_channels` bounce (FR-015).
- [ ] T070 [P] [US5] Test in `zerver/tests/test_email_mirror.py`: mail with `Auto-Submitted` (other than `no`), a delivery-status report, or sent by the gateway itself is not processed and gets no bounce (FR-033; A17).
- [ ] T071 [P] [US5] Test in `zerver/tests/test_email_mirror.py`: a sender over `EMAIL_IN_RATE_LIMIT_PER_SENDER_PER_HOUR` (20) gets a `rate_limited` bounce with a retry time, and senders are limited separately from each other (FR-032; `data-model.md` §9).
- [ ] T072 [P] [US5] Test in `zerver/tests/test_email_mirror.py`: replies pass the same body-length, attachment, and rate checks as new posts (FR-022).

### Implementation for User Story 5

- [ ] T073 [US5] In `validate_to_address` (`zerver/lib/email_mirror.py`), route unknown addresses on the gateway host to `EMAIL_IN_CATCH_ALL_CHANNEL` when it is set, and bounce with `unknown_address` otherwise (FR-036, FR-037; `contracts/inbound-address-format.md` "Catch-all"). Constrained field: `data-model.md` §6 `EMAIL_IN_CATCH_ALL_CHANNEL`.
- [ ] T074 [US5] Reject bodies over `MAX_MESSAGE_LENGTH` in an email-specific check in `zerver/lib/email_mirror.py` with a `too_large_body` bounce. Do not change `normalize_body` in `zerver/lib/message.py`, so in-app behavior is unchanged (FR-031; D-T5; `research.md` Decision 5 and Unresolved item 4).
- [ ] T075 [US5] Detect multiple channel or reply addresses across To, Cc, and envelope recipients in `zerver/lib/email_mirror.py`. Reject with `multiple_channels` and post nothing (FR-015, FR-016).
- [ ] T076 [US5] Drop automatic mail, delivery reports, and the gateway's own mail in `zerver/lib/email_mirror.py` before any post or bounce (FR-033; A17).
- [ ] T077 [US5] Add a per-sender-address rate limit in `zerver/lib/email_mirror.py`, using `EMAIL_IN_RATE_LIMIT_PER_SENDER_PER_HOUR`. The existing `RateLimitedRealmMirror` rule in `zproject/computed_settings.py` is per realm and is not enough (FR-032; `research.md` "Rate limiting"). Constrained field: `data-model.md` §9 `EMAIL_IN_RATE_LIMIT_PER_SENDER_PER_HOUR`.
- [ ] T078 [US5] Apply the body, attachment, and rate checks to the reply path in `process_missed_message` (`zerver/lib/email_mirror.py`) (FR-022).

**Checkpoint**: User Story 5 works on its own. No email is silently lost, and loops and floods are contained.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Retention, documentation, UI verification, and rollout checks that affect several stories.

- [ ] T079 Store raw inbound bytes for each email in the restricted file store and link them to the audit row, in `zerver/lib/email_inbound_audit.py` (`data-model.md` §4; FR-039).
- [ ] T080 Add the retention job that deletes `InboundEmailRaw` rows and files older than 7 days, plus an admin-only `manage.py` command in `zerver/management/commands/` that retrieves raw mail. It must not be exposed through a realm-admin API (FR-039; A19; `data-model.md` §4). Constrained field: `data-model.md` `InboundEmailRaw.received_at`.
- [ ] T081 [P] Update `docs/subsystems/email.md` for the new behavior: authenticated attribution, reply addresses, remote images, and catch-all (`plan.md` Structure).
- [ ] T082 [P] Update `docs/production/email-gateway.md`: the `EMAIL_IN_*` settings, the trusted-MTA requirement for `EMAIL_IN_TRUSTED_AUTHSERV_IDS`, and that the feature is off by default (`plan.md` open risks).
- [ ] T083 [P] Add a help-center article under `starlight_help/src/content/docs/` on sending email to a channel: the address, enabling it, rotation, and bounces. Follow `docs/documentation/helpcenter.md` (user-facing change, FR-002–FR-005).
- [ ] T084 Run the visual check with the `visual-test` skill on the channel settings page: disabled and enabled states, copy button, rotate action, and a private channel as a non-subscriber. Check light and dark themes and narrow widths (`.claude/rules/ui-testing.md`; `quickstart.md` Visual check).
- [ ] T085 Walk through quickstart.md Scenarios 1–8 in the development environment and record the results.
- [ ] T086 Run `./tools/lint` and `./tools/run-mypy` on changed files, `./tools/test-backend` on the modules named in quickstart.md, and `./tools/test-js-with-node`, before each commit.
- [ ] T087 Security review of the `EMAIL_IN_TRUSTED_AUTHSERV_IDS` handling and the remote-image fetcher (`research.md` Decisions 1 and 3; A1, A10). This is a human gate before rollout (FR-040).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001 and T002 can run in parallel.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories. T003, T004, and T005 are separate migrations and should be separate commits. T006, T007, and T009 are independent [P] files.
- **User Stories (Phase 3+)**: All depend on Foundational. US1 is the MVP. US2 reuses the auth module (T007) and the reply path, so it can proceed in parallel with US1 after Foundational. US3, US4, and US5 are independent of one another after Foundational.
- **Polish (Phase 8)**: Depends on the stories that it documents. T087 depends on all of them.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories.
- **US2 (P1)**: After Foundational. Shares the From-match and permission code with US1 (T020, T021), so coordinate those tasks.
- **US3 (P2)**: After Foundational. Independent of US1 and US2 except for the shared upload path.
- **US4 (P2)**: After Foundational. T063 and T064 depend on T058 and T059.
- **US5 (P2)**: After Foundational. T078 depends on T033 and T034 (US2).

### Within Each User Story

- Tests are written before implementation and must fail first.
- Matching and authentication before posting. Posting before replies and remote images.
- Story complete before moving to the next priority.

### Parallel Opportunities

- Setup: T001 and T002.
- Foundational: T006, T007, T008, T009, and T010 touch different files.
- US1 tests T013–T019 are all [P] in one test module, so they can be written in one pass.
- Story tests are [P] within each story and across stories, since different stories can be staffed in parallel.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 (write together, all in zerver/tests/test_email_mirror.py):
Task: "T013 posts as matched user in topic from subject"
Task: "T015 no-account and multiple-account bounces"
Task: "T016 auth-fail drops with no post and no bounce"

# Implementation for US1 (sequential, shared file zerver/lib/email_mirror.py):
Task: "T020 From-to-user match"
Task: "T021 attribution change"
Task: "T022 topic derivation"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001–T002).
2. Complete Phase 2: Foundational (T003–T012). This is the critical gate.
3. Complete Phase 3: User Story 1 (T013–T024).
4. **STOP and VALIDATE**: Run quickstart.md Scenario 1 and Scenario 2 (auth failure).
5. Enable only on a design-partner realm if ready.

### Incremental Delivery

1. Setup + Foundational: schema, auth, audit, bounce, and master switch off by default.
2. US1: authenticated posting as the user (MVP).
3. US2: two-way email for channel notifications.
4. US3: attachments, inline images, and restricted remote images.
5. US4: admin controls and rotation.
6. US5: bounces for every rejection path, catch-all, limits, loop prevention.
7. Polish: retention, docs, visual check, security review (T087) before rollout.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- [Story] labels map each task to a user story for traceability.
- Each migration (T003, T004, T005, T061) is a separate commit (AGENTS.md commit discipline).
- The commit plan in plan.md (steps 1–19) maps onto these phases. Each commit must pass lint and tests.
- Do not reference line numbers in comments, commit messages, or PR descriptions.
- Avoid: vague tasks, two tasks editing the same function in parallel, and cross-story changes that break independence.
