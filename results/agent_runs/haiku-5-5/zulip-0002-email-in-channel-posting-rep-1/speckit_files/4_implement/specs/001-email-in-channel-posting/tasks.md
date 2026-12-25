# Tasks: Email-In Channel Posting

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `AGENTS.md` requires tests for every server change, and the plan's test-file list names them. Each story phase therefore has test tasks that are written before the implementation tasks they cover.

**Organization**: Tasks are grouped by user story (priorities from spec.md) so each story can be implemented, tested, and delivered as an increment. Commit boundaries follow the plan's "Commit plan"; where a task says "separate commit", keep it separate.

**Decisions recorded by this task generation** (nobody was available to confirm them; each can be overturned in review):

- Tests are mandatory per repository rules, not optional as the template suggests.
- Story phases follow the spec priority order. Stories with the same priority (US1, US2 at P1; US3, US4, US5 at P2) are ordered by their plan commit order.
- Tasks that depend on an `Authentication-Results` header assume the header format in `contracts/inbound-mail.md` section 2.
- The catch-all setting (FR-033) has no API contract in `contracts/`. T085 chooses the realm settings path and flags it for review.
- The retention cleanup (FR-038) is placed in the final phase because it is cross-cutting. It must still land before rollout.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US6)
- Include exact file paths in descriptions
- Where a task implements a constrained field, it cites `data-model.md` and the exact `Entity.field`

## Path Conventions

Single Zulip repository. Paths are project-relative to the repository root.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm assumptions the plan left open and add the server settings with no behavior change.

- [X] T001 Confirm the unit and value of `MAX_FILE_UPLOAD_SIZE` in `zproject/default_settings.py` against the in-app upload size check, and record the result in `specs/001-email-in-channel-posting/research.md` (R-7). Attachment limits (FR-036) depend on it.
- [X] T002 Identify the HTTP client that server-side code already depends on (`git grep -n "^import requests\|^import urllib3\|^import httpx" -- zerver zproject`, and `requirements/`), and record the choice in `specs/001-email-in-channel-posting/research.md` (R-6). Do not add a dependency.
- [X] T003 [P] Add the server settings `EMAIL_POSTING_ENABLED` (default `False`), `EMAIL_GATEWAY_AUTHSERV_ID` (default `""`), `EMAIL_POSTING_RATE_LIMIT_PER_SENDER` (default `30`), and `EMAIL_POSTING_REMOTE_IMAGE_HOSTS` (default `[]`) to `zproject/default_settings.py` (plan D-6). Add a test in `zerver/tests/test_email_mirror.py` that the defaults are off and empty. This is the prep commit with no behavior change.

**Checkpoint**: Settings exist with safe defaults; open research items are resolved.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migrations, token handling, sender authentication, audit recording, account matching, and bounce sending. Every user story uses these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T004 [P] Add the `ChannelInboundEmailAddress` model to `zerver/models/streams.py` with fields `realm`, `channel`, `email_token`, `email_posting_enabled`, `date_created`, `date_replaced`, and `replaced` (data-model.md `ChannelInboundEmailAddress.realm`, `ChannelInboundEmailAddress.channel`, `ChannelInboundEmailAddress.email_token` (CharField(32), unique, indexed), `ChannelInboundEmailAddress.email_posting_enabled` (default `False`), `ChannelInboundEmailAddress.replaced` (default `False`), `ChannelInboundEmailAddress.date_replaced` (nullable)). Enforce at most one row per channel with `replaced = False` (data-model.md, `ChannelInboundEmailAddress` constraints).
- [X] T005 [P] Add the `InboundEmailEvent` model in a new module `zerver/models/inbound_email.py`, registered in `zerver/models/__init__.py`, with fields `realm` (nullable), `sender_address` (EmailField, lowercased), `sender_authenticated`, `user_profile` (nullable), `channel` (nullable), `target_address_kind` (choices `channel`, `reply`, `catch_all`, `unknown`), `outcome` (choices `posted`, `bounced`, `not_posted_no_bounce`), `reason` (nullable), `message_id_header` (indexed), `date_received` (indexed), and `raw_mail` (BinaryField, nullable). Add the index on `(realm, message_id_header)`. Cite `data-model.md` `InboundEmailEvent.*` for each field.
- [X] T006 [P] Add `Realm.email_catch_all_channel` as a nullable foreign key to `Stream` with `on_delete=SET_NULL` in `zerver/models/realms.py` (data-model.md `Realm.email_catch_all_channel`, catch-all setting entity).
- [X] T007 Generate the additive migration(s) in `zerver/migrations/` for T004 to T006, following `docs/subsystems/schema-migrations.md`. Flag the migration for review before merge, as plan.md "Items for human review" requires. Depends on T004, T005, T006.
- [X] T008 Add channel inbound token generation and decoding to `zerver/lib/email_mirror_helpers.py`, mirroring `generate_email_token_for_stream`. The token is the routing key and is 32 characters (data-model.md `ChannelInboundEmailAddress.email_token`).
- [X] T009 [P] Add unit tests in `zerver/tests/test_email_mirror.py` for T008: token length is 32, encode/decode round trip, unknown token decodes to nothing, and per-sender tokens (`ChannelEmailAddress`) still work unchanged (plan D-1).
- [X] T010 Add `get_or_create_channel_inbound_address` and the replace helper to `zerver/lib/email_mirror_helpers.py`. Replace marks the current row `replaced = True` with `date_replaced` set and creates a new active row in one transaction (data-model.md state transitions). Depends on T008.
- [X] T011 [P] Implement sender authentication in `zerver/lib/email_mirror.py`. Read `Authentication-Results` only from the header whose `authserv-id` equals `EMAIL_GATEWAY_AUTHSERV_ID`, using the topmost such header. Pass when `dkim=pass` with `header.d` equal to or a parent of the `From` domain, or `spf=pass` aligned to the `From` domain. An empty setting means every message is unauthenticated (contracts/inbound-mail.md section 2; plan D-2; FR-006).
- [X] T012 Add tests in `zerver/tests/test_email_mirror.py` for T011: a header from an untrusted `authserv-id` is ignored, a header added by the sender is ignored, the topmost trusted header is used, an empty setting fails closed, `dkim=fail` fails, relaxed alignment passes, and `spf=pass` aligned passes. Depends on T011.
- [X] T013 [P] Implement `record_inbound_email_event` in `zerver/lib/email_mirror.py`. It stores the sender address lowercased, exactly one outcome, the reason, the `Message-ID` header, `date_received`, and the raw mail for the retention window (FR-016, FR-037; data-model.md `InboundEmailEvent.outcome`, `InboundEmailEvent.reason`, `InboundEmailEvent.raw_mail`).
- [X] T014 Implement account matching in `zerver/lib/email_mirror.py`. Match the `From` address case-insensitively against `UserProfile.delivery_email` among active, non-mirror-dummy users of the realm. Return the matches so the caller can distinguish none, one, and many (research R-9; FR-007 to FR-010).
- [X] T015 Add tests in `zerver/tests/test_email_mirror.py` for T014: case-insensitive match, deactivated user excluded, mirror dummy excluded, zero matches, two matches.
- [X] T016 [P] Create bounce templates `templates/zerver/emails/email_posting_bounce.txt`, `email_posting_bounce.html`, and `email_posting_bounce.subject.txt`, with the reason texts from `contracts/bounce-notice.md` (Reason texts table).
- [X] T017 Implement `send_email_posting_bounce` in `zerver/lib/email_mirror.py` using `send_email` from `zerver/lib/send_email.py`. From is the gateway no-reply identity, there is no `Reply-To`, the header is `Auto-Submitted: auto-replied`, and the body quotes only the sender's own message. The channel name appears only if the sender can access that channel (contracts/bounce-notice.md; FR-028 to FR-031). Depends on T016.
- [X] T018 Add tests in `zerver/tests/test_email_mirror.py` for T017: headers, no `Reply-To`, reason text, quoting of the sender's message only, and the channel name hidden from a sender who cannot access it. Depends on T017.

**Checkpoint**: Foundation ready. Models, authentication, audit, account matching, and bounces are tested. User story work can begin.

---

## Phase 3: User Story 1 - Email a channel and appear as myself (Priority: P1) 🎯 MVP

**Goal**: An authenticated email to a channel's inbound address posts as the matching active user, in the topic from its subject, subject to the same posting rules as the app.

**Independent Test**: Send an authenticated email from an active member's `delivery_email` to the channel address. The post appears, shown as that user, in the subject's topic. Send the same `From` without authentication. Nothing is posted as that user, the event is recorded, and no bounce is sent.

### Tests for User Story 1

- [X] T019 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: an authenticated active member posts to a public channel as themselves, topic "Q1 plan", event `posted` (spec US1 scenario 1).
- [X] T020 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: the same mail without passing authentication posts nothing, records `not_posted_no_bounce`, and sends no bounce (US1 scenario 2; FR-030).
- [X] T021 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: a private channel member's mail posts (US1 scenario 3); a non-subscriber gets a `not_permitted` bounce that does not name the channel (US1 scenario 4; FR-029).
- [X] T022 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: `no_account`, `multiple_accounts`, and `deactivated` each refuse the post and bounce the authenticated sender with the right reason (FR-008 to FR-010).
- [X] T023 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: an empty subject or one with only "Re:" uses the channel's default topic; a subject over the topic length limit is shortened and the full subject appears in the body (FR-012).
- [X] T024 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: a duplicate `Message-ID` is posted once and the second copy is recorded as `not_posted_no_bounce` with reason `duplicate` (FR-015).
- [X] T025 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: beyond `EMAIL_POSTING_RATE_LIMIT_PER_SENDER` per hour, further mail is not posted, one `rate_limited` bounce is sent, and the remainder is recorded. The key is the case-folded sender address (FR-035).
- [X] T026 [P] [US1] Test in `zerver/tests/test_email_mirror.py`: with `EMAIL_POSTING_ENABLED` off, channel mail is not processed, no post is made, and no bounce is sent (FR-039; spec edge case).

### Implementation for User Story 1

- [X] T027 [US1] Route channel tokens in `zerver/lib/email_mirror.py`: decode the token, look up the `ChannelInboundEmailAddress` row by `email_token`, and pass the row to the worker. Replaced and disabled rows also go to the worker so they can be refused and recorded (contracts/inbound-mail.md section 3; data-model.md `ChannelInboundEmailAddress.replaced`, `ChannelInboundEmailAddress.email_posting_enabled`). Depends on T010.
- [X] T028 [US1] Update `ZulipMessageHandler.handle_RCPT` in `zerver/lib/email_mirror_server.py`: accept any decodable channel inbound address (enabled, disabled, or replaced) and keep rejecting unknown addresses. Permission and disabled checks move to the worker (plan D-4).
- [X] T029 [US1] Implement the channel path in `zerver/lib/email_mirror.py`. If the switch is off, return without processing. Otherwise: authenticate, match the account (T014), check that the channel is not replaced, not disabled, and not archived, check posting permission with the same rules as the app, then post. Every branch records one outcome (FR-011, FR-016). Depends on T011, T013, T014, T017, T027.
- [X] T030 [US1] Build the topic in `zerver/lib/email_mirror.py`: remove reply prefixes, use the channel's default topic when the result is empty, and truncate to the existing topic length constant (confirm its name with `git grep`). The full subject goes into the body when truncated (FR-012).
- [X] T031 [US1] Convert plain and HTML bodies to Zulip Markdown in `zerver/lib/email_mirror.py`, using `zerver/lib/markdown/from_html.py`. Remove scripts, styles, and hidden elements (FR-021).
- [X] T032 [US1] Post through the same send path the app uses (`zerver/actions/message_send.py`), with the matched user as sender. Do not add a separate posting path (FR-011, FR-005).
- [X] T033 [US1] Add the per-sender rate limit in `zerver/lib/email_mirror.py` with `RateLimitedObject` from `zerver/lib/rate_limiter.py`, keyed on the case-folded sender address and sized by `EMAIL_POSTING_RATE_LIMIT_PER_SENDER`. Send one `rate_limited` bounce per window (contracts/bounce-notice.md Limits; FR-035).
- [X] T034 [US1] Implement duplicate suppression in `zerver/lib/email_mirror.py` by looking up `InboundEmailEvent.message_id_header`, scoped to the realm, within the retention window (data-model.md `InboundEmailEvent.message_id_header`; FR-015).
- [X] T035 [US1] Keep the worker entry point `zerver/worker/email_mirror.py` unchanged in signature, and confirm that every branch in T029 calls `record_inbound_email_event` exactly once (FR-016, FR-037).

**Checkpoint**: User Story 1 works end to end and is testable alone. This is the MVP increment.

---

## Phase 4: User Story 2 - Reply to a channel message by email (Priority: P1)

**Goal**: A reply to a notification email posts to the original channel and topic, as the user the reply address was issued to. Replies are accepted from that user only.

**Independent Test**: Trigger a notification for a channel message. Reply from the recipient's authenticated account and confirm the post lands in the original channel and topic. Reply from a different authenticated user and confirm the reply is refused and bounced.

### Tests for User Story 2

- [X] T036 [P] [US2] Test in `zerver/tests/test_email_mirror.py`: a reply from the recipient's authenticated account posts to channel "general", topic "Release notes", as that user (US2 scenario 1).
- [X] T037 [P] [US2] Test in `zerver/tests/test_email_mirror.py`: a reply to a notification from 40 days earlier is accepted and posts to the original topic (US2 scenario 2; FR-019; SC-003).
- [X] T038 [P] [US2] Test in `zerver/tests/test_email_mirror.py`: a reply from another authenticated user gets a `reply_wrong_user` bounce and records `bounced` (US2 scenario 3; FR-018).
- [X] T039 [P] [US2] Test in `zerver/tests/test_email_mirror.py`: a reply whose referenced message is deleted, or whose user lost channel access, gets a `reply_unavailable` bounce that quotes only the sender's message (US2 scenario 4; FR-031).
- [X] T040 [P] [US2] Test in `zerver/tests/test_email_mirror.py`: after the referenced message is renamed to another topic, the reply follows the new topic (FR-013). With `EMAIL_POSTING_ENABLED` off, a reply from any mail client with the token is accepted as before (plan D-3).
- [X] T041 [P] [US2] Test in `zerver/tests/test_email_mirror.py`: replies to direct-message notifications keep their current behavior (FR-020).
- [X] T042 [P] [US2] Test in `zerver/tests/test_message_notification_emails.py`: each channel notification still carries a reply address unique to its (message, user) pair (FR-017; data-model.md `Reply address`).
- [X] T043 [P] [US2] Test in `zerver/tests/test_email_mirror.py`: quoted earlier text and common signatures are removed when reliably detected and kept otherwise (FR-027).

### Implementation for User Story 2

- [X] T044 [US2] Add the identity check to the reply path `process_missed_message` in `zerver/lib/email_mirror.py`. When `EMAIL_POSTING_ENABLED` is on, require authentication and require the matched account to equal `MissedMessageEmailAddress.user_profile` (data-model.md `Reply address.user_profile`). Emit `reply_wrong_user` on mismatch and record the attempt (FR-018; plan D-3). Depends on T011, T014, T017.
- [X] T045 [US2] In `zerver/lib/email_mirror.py`, map a missing referenced message or lost channel access to `reply_unavailable`, reusing the access check already in `validate_to_address` (FR-019; contracts/inbound-mail.md section 5).
- [X] T046 [US2] Remove quoted history and signatures from channel posts in `zerver/lib/email_mirror.py` with the existing `talon` dependency, applied only where the boundary is reliably found (FR-027).
- [X] T047 [US2] Confirm `zerver/lib/email_notifications.py` and `create_missed_message_address` are unchanged for notification content, and add only what T042 requires. Do not change the outbound notification content (spec Assumptions).

**Checkpoint**: User Stories 1 and 2 both work. The P1 scope (MVP) is complete.

---

## Phase 5: User Story 3 - Ticketing system posts updates with attachments (Priority: P2)

**Goal**: An automated sender's authenticated updates post under its identity with attachments that open in the channel. Oversized attachments cause a bounce, not a partial post. Automated notices are never posted or bounced.

**Independent Test**: Send authenticated mail with two attachments to a channel and confirm both open. Send an attachment over the limit and confirm nothing posts and a bounce is sent. Send an out-of-office reply and confirm it is recorded but not posted and not bounced.

### Tests for User Story 3

- [X] T048 [P] [US3] Test in `zerver/tests/test_email_mirror.py`: mail with two attachments posts both, and each is linked and openable from the message (US3 scenario 1; FR-022).
- [X] T049 [P] [US3] Test in `zerver/tests/test_email_mirror.py`: an attachment over `MAX_FILE_UPLOAD_SIZE` causes no post at all and an `attachment_too_large` bounce that quotes the original message and names the channel the sender may see (US3 scenario 2; FR-036; FR-028).
- [X] T050 [P] [US3] Test in `zerver/tests/test_email_mirror.py`: mail with `Auto-Submitted` other than `no`, `multipart/report`, or bounce content is not posted, is not bounced, and is recorded. A bounce never produces a bounce (US3 scenario 3; FR-030; spec edge case).
- [X] T051 [P] [US3] Test in `zerver/tests/test_email_mirror.py`: a corrupt or unsupported attachment is replaced by a note and the rest of the message posts (spec edge case).
- [X] T052 [P] [US3] Test in `zerver/tests/test_email_mirror.py`: a body that cannot be parsed causes no post and an `unreadable` bounce that quotes the original content (spec edge case).

### Implementation for User Story 3

- [X] T053 [US3] Store attachments through `upload_message_attachment` in `zerver/lib/upload/__init__.py`, with the same type and size rules as in-app uploads (FR-022, FR-036). Check every attachment's size before posting, so the post is all-or-nothing, in `zerver/lib/email_mirror.py`.
- [X] T054 [US3] Replace unsupported or corrupt attachments with a note in the post, in `zerver/lib/email_mirror.py` (spec edge case).
- [X] T055 [US3] Detect automated notices and bounces (`Auto-Submitted`, `multipart/report`, delivery-status content) in `zerver/lib/email_mirror.py`. Record them as `not_posted_no_bounce`, and never send a bounce for them (FR-030; plan pre-mortem "Bounce loops").
- [X] T056 [US3] Detect unreadable bodies in `zerver/lib/email_mirror.py` and send the `unreadable` bounce with the original quoted (contracts/inbound-mail.md section 5).

**Checkpoint**: User Story 3 works independently on top of User Story 1.

---

## Phase 6: User Story 4 - Inline and remote images render in the post (Priority: P2)

**Goal**: Inline images and images linked from HTML render in the post. Remote fetches are restricted to public or approved hosts. A failed image never blocks the post.

**Independent Test**: Send mail with an embedded picture, one link to a public image host, and one link to an approved internal host. All three render. Send a link to an unapproved private address. The post appears with a note in place of the image, and nothing is fetched.

### Tests for User Story 4

- [X] T057 [P] [US4] Test in `zerver/tests/test_email_mirror.py`: an embedded inline picture renders inline in the post (US4 scenario 1; FR-023).
- [X] T058 [P] [US4] Test in `zerver/tests/test_email_mirror_remote_images.py`: an image from a public host is fetched, thumbnailed, and rendered; an image from a host on `EMAIL_POSTING_REMOTE_IMAGE_HOSTS` is fetched (US4 scenarios 2 and 3; FR-024).
- [X] T059 [P] [US4] Test in `zerver/tests/test_email_mirror_remote_images.py`: loopback, link-local, and private resolved addresses are refused unless the host is approved, and non-`http`/`https` schemes are refused (FR-025).
- [X] T060 [P] [US4] Test in `zerver/tests/test_email_mirror_remote_images.py`: a redirect to a private address is refused, each redirect hop is checked, and the connection uses the IP that was checked (DNS rebinding; plan pre-mortem).
- [X] T061 [P] [US4] Test in `zerver/tests/test_email_mirror_remote_images.py`: exceeding the size limit or the time limit yields no bytes, and the post still appears with a "could not be retrieved" note (FR-026; US4 scenario 5).
- [X] T062 [P] [US4] Test in `zerver/tests/test_email_mirror.py`: an unreachable image host still posts the message with the note (US4 scenario 5; spec Assumptions).

### Implementation for User Story 4

- [X] T063 [US4] Store inline image parts through `upload_message_attachment` and the thumbnail path in `zerver/lib/thumbnail.py`, in `zerver/lib/email_mirror.py` (FR-023).
- [X] T064 [US4] Create `zerver/lib/email_mirror_remote_images.py`. Resolve each host, refuse loopback, link-local, and private addresses unless the host is in `EMAIL_POSTING_REMOTE_IMAGE_HOSTS`, connect to the checked IP, re-check every redirect hop, and enforce size and time limits. Return bytes or nothing (plan D-8; FR-024 to FR-026). Use the HTTP client chosen in T002. Put it in a separate commit, per plan.
- [X] T065 [US4] Wire the fetcher into HTML body processing in `zerver/lib/email_mirror.py`. Fetched bytes go through the upload and thumbnail path. Failures become a note and never block posting (FR-026). Depends on T064.

**Checkpoint**: User Story 4 works independently on top of User Story 1.

---

## Phase 7: User Story 5 - Find, share, and turn off a channel's email address (Priority: P2)

**Goal**: Channel administrators can see, copy, enable or disable, and replace a channel's inbound address. Replacing it stops the old address from routing mail.

**Independent Test**: As an administrator, open settings for a public and a private channel and copy the address. Disable posting and confirm mail gets a `channel_disabled` bounce. Replace the address and confirm the old one bounces with `channel_replaced`.

### Tests for User Story 5

- [X] T066 [P] [US5] Test in `zerver/tests/test_email_posting_channel_address.py`: the GET endpoint returns the address to public-channel users who can see it and to private-channel members. A non-member of a private channel gets the standard "channel does not exist" error (FR-002; contracts/channel-inbound-address-api.md section 1).
- [X] T067 [P] [US5] Test in `zerver/tests/test_email_posting_channel_address.py`: PATCH `email_posting_enabled` and POST replace are refused with 403 for non-administrators, and refused with 400 when `EMAIL_POSTING_ENABLED` is off (contracts section 2 and 3; FR-003, FR-004).
- [X] T068 [P] [US5] Test in `zerver/tests/test_email_posting_channel_address.py`: the stream update event is sent only to users who can see the address (contracts section Event; FR-002).
- [X] T069 [P] [US5] Test in `zerver/tests/test_email_mirror.py`: authenticated mail to a disabled channel gets a `channel_disabled` bounce and nothing posts (US5 scenario 3; FR-003).
- [X] T070 [P] [US5] Test in `zerver/tests/test_email_mirror.py`: after replacement, mail to the old address gets a `channel_replaced` bounce and does not post, and the new address posts (US5 scenario 4; FR-004).

### Implementation for User Story 5

- [X] T071 [US5] Add the GET, PATCH, and replace views in `zerver/views/streams.py` (contracts/channel-inbound-address-api.md). Enforce visibility, admin-only changes, and the server switch.
- [X] T072 [US5] Register the three routes in `zproject/urls.py` (or the API URL module where channel routes are registered; confirm with `git grep`). Depends on T071.
- [X] T073 [US5] Add the replace action in `zerver/actions/streams.py`. Mark the old row `replaced` with `date_replaced` set, and create the new active row in one transaction (data-model.md state transitions for `ChannelInboundEmailAddress.replaced`). Depends on T010.
- [X] T074 [US5] Add the stream update event for changes to `email_posting_enabled` and replacement, in `zerver/lib/events.py` and the action. Send it only to users who can see the address (contracts section Event).
- [X] T075 [US5] Add OpenAPI entries for the three endpoints to `zerver/openapi/zulip.yaml`, with double-entry changelog entries per `.claude/rules/api-changelog.md`.
- [X] T076 [US5] Handle disabled, replaced, archived, and deleted channels in the worker path in `zerver/lib/email_mirror.py`: refuse with the matching reason, bounce if the sender is authenticated, and record the event (FR-003; spec edge case "Channel is archived or deleted").
- [X] T077 [US5] Add the channel settings controls in `web/src/stream_edit.ts` and its settings template: show the address, copy it, enable or disable posting, and replace with a confirmation. Show them only when the server switch is on (FR-001 to FR-004; SC-007).
- [X] T078 [P] [US5] Add web unit tests for the new settings logic under `web/tests/`, and run `./tools/test-js-with-node`.
- [ ] T079 [US5] Check the settings UI with the visual-test skill and the checklist in `.claude/rules/ui-testing.md`: light and dark themes, widths 1920, 1280, and 480, translated-string length, keyboard navigation, and screen reader labels. Depends on T077.

**Checkpoint**: User Story 5 works independently; channel administrators can manage the address.

---

## Phase 8: User Story 6 - Nothing is silently lost (Priority: P3)

**Goal**: Mail to an unknown address goes to the realm's catch-all channel when one is set. Mail to two or more channel addresses is refused. Everything else gets a recorded outcome.

**Independent Test**: Send authenticated mail to an address that matches no channel. It posts to the catch-all, attributed to the sender. Send unauthenticated mail to the same address and confirm it is recorded but not posted.

### Tests for User Story 6

- [X] T080 [P] [US6] Test in `zerver/tests/test_email_mirror.py`: authenticated, permitted mail to an unknown address posts to the catch-all channel, attributed to the sender, with an event recorded (US6 scenario 1; FR-032).
- [X] T081 [P] [US6] Test in `zerver/tests/test_email_mirror.py`: with no catch-all, or with the catch-all channel deleted (`SET_NULL`), authenticated mail to an unknown address gets an `address_not_valid` bounce (US6 scenario 2; FR-034; data-model.md `Realm.email_catch_all_channel`).
- [X] T082 [P] [US6] Test in `zerver/tests/test_email_mirror.py`: a catch-all-permitted sender who is unauthenticated gets no post, no bounce, and a recorded event (US6 scenario 3).
- [X] T083 [P] [US6] Test in `zerver/tests/test_email_mirror.py`: mail to two or more channel addresses posts nowhere, sends a `multi_recipient` bounce if authenticated, and records the outcome (FR-014; plan D-5).

### Implementation for User Story 6

- [X] T084 [US6] In `zerver/lib/email_mirror_server.py`, accept RCPT for unknown addresses only when a catch-all exists, and otherwise keep `550 5.1.1` (contracts/inbound-mail.md section 3).
- [X] T085 [US6] Set and read `Realm.email_catch_all_channel` (data-model.md), default `#email` (FR-033). The plan has no contract for this admin surface. Use the existing realm-settings update path, `zerver/actions/realm_settings.py` with `zerver/views/realm.py`, and add an OpenAPI entry with changelog if it is an API change. Flag this choice in the PR for review.
- [X] T086 [US6] In `zerver/lib/email_mirror_server.py`, have `handle_message` publish one event carrying all recipients when there is more than one (plan D-5). In `zerver/lib/email_mirror.py`, refuse multi-recipient events (FR-014).
- [X] T087 [US6] In `zerver/lib/email_mirror.py`, add catch-all routing for unknown addresses that uses `Realm.email_catch_all_channel` and the same authentication and permission checks as channel mail (FR-032, FR-034; spec Assumptions "Catch-all uses the same checks"). Depends on T085.

**Checkpoint**: All six user stories are implemented and independently testable.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Retention, access control, documentation, release notes, and final verification.

- [X] T088 Implement the daily retention job in `zerver/management/commands/` (follow the existing cleanup-job conventions; `git grep` for the nearest existing daily cleanup). It clears `InboundEmailEvent.raw_mail` older than 7 days and keeps the row for the audit record. It deletes replaced `ChannelInboundEmailAddress` rows on the same cadence (data-model.md Retention; FR-038). Add tests. Settle the audit-record retention period with the reviewer (data-model.md open question).
- [X] T089 [P] Verify that `InboundEmailEvent.raw_mail` is never exposed through any API or UI, and that only realm administrators can view events (FR-038; data-model.md Access). Add a test in `zerver/tests/test_email_posting_channel_address.py`.
- [X] T090 [P] Write the help center article for channel email addresses under `starlight_help/src/content/docs/`. Read `docs/documentation/helpcenter.md` first (AGENTS.md).
- [X] T091 [P] Write the admin setup section in `docs/production/email-gateway.md`: `EMAIL_POSTING_ENABLED`, `EMAIL_GATEWAY_AUTHSERV_ID` and the MTA requirement, `EMAIL_POSTING_REMOTE_IMAGE_HOSTS`, and raw-mail retention.
- [X] T092 Add a changelog entry in `docs/overview/changelog.md` (write-changelog skill). It must call out the reply-address check (plan D-3, pre-mortem "Existing replies silently rejected").
- [X] T093 Run `./tools/lint` and `./tools/run-mypy` on the changed files, then `./tools/test-backend zerver.tests.test_email_mirror`, `zerver.tests.test_email_mirror_remote_images`, `zerver.tests.test_email_posting_channel_address`, and `zerver.tests.test_message_notification_emails`, and `./tools/test-js-with-node`. Run them in the background.
- [ ] T094 Walk through scenarios A to I in `specs/001-email-in-channel-posting/quickstart.md` and record the results.
- [ ] T095 Run the `/self-review` checklist. Prepare the PR description listing the plan's "Items for human review": sender-authentication design (D-2), remote image fetching (D-8), the reply-address behavior change (D-3), the migrations (D-1, D-6, D-7), external partner accounts, and raw mail in the database (D-7).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phases 3 to 8)**: Depend on Foundational.
  - US1 (P1) is the MVP and blocks US2, US3, US4, US5 (the worker path), and US6.
  - US2 (P1) depends on US1's worker path (T029) and the foundation.
  - US3 (P2) depends on US1.
  - US4 (P2) depends on US1 and the attachment path in US3 (T053).
  - US5 (P2) depends on US1 for the worker's disabled and replaced checks (T076), and on T010 and T073.
  - US6 (P3) depends on US1 and T085 for the catch-all setting.
- **Polish (Phase 9)**: Depends on the stories it documents. T088 must land before rollout.

### Within Each Story

- Tests precede the implementation they cover.
- Models before services, services before views, views before the UI.

### Parallel Opportunities

- Phase 1: T003 is independent of T001 and T002.
- Phase 2: T004, T005, T006 touch different files. T009, T011, T013, T016 run in parallel with them.
- Each story's test tasks marked [P] can be written in parallel.
- US3, US4, and US5 can run in parallel after US1 lands, because they touch different parts of the worker and different web files.
- Polish documentation tasks T090 to T092 are independent of each other.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 (all in zerver/tests/test_email_mirror.py, so write them in one pass):
Task: "T019 authenticated member posts to public channel"
Task: "T020 unauthenticated mail posts nothing"
Task: "T021 private channel member and non-subscriber"

# Implementation is sequential within zerver/lib/email_mirror.py:
Task: "T027 route channel tokens"  then  "T029 channel worker path"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1). Stop and validate: authenticated mail posts as the sender, unauthenticated mail does not.
3. Complete Phase 4 (US2). Validate reply behavior.
4. Both P1 stories form the MVP. They stay behind `EMAIL_POSTING_ENABLED` (off by default).

### Incremental Delivery

1. Foundation, then US1 and US2 (MVP).
2. Add US3 (attachments and automated notices), then US4 (images).
3. Add US5 (channel address controls, API, UI).
4. Add US6 (catch-all and multi-recipient).
5. Polish: retention, docs, changelog, and final verification.

---

## Notes

- [P] tasks touch different files or have no dependency on an incomplete task.
- [Story] labels map each task to its user story.
- Every task that changes a constrained field cites `data-model.md` and the exact `Entity.field`.
- Commit according to the plan's commit plan. Each commit must pass lint and its own tests.
- Verify tests fail before implementing them.
- Stop at any checkpoint to validate a story independently.

## Implementation notes

Decisions made during `/speckit-implement`, with no maintainer available to confirm them:

- T008/T010: channel tokens reuse the `ChannelInboundEmailAddress.email_token` model default (`generate_email_token_for_stream`), with no separate wrapper.
- T017: bounces are built with `EmailMultiAlternatives` rather than `send_email`, because `send_email` adds a `Reply-To` for NOREPLY and the contract forbids one. Headers are `Auto-Submitted: auto-replied` and `X-Auto-Response-Suppress: All`.
- T017: bounce reason texts live in a Python dict in `zerver/lib/email_mirror.py`, following `contracts/bounce-notice.md`.
- Channel-address API refusals for non-administrators return `400` (`CannotAdministerChannelError`), not `403`. The contract was updated to match.
- T085: the catch-all channel is set through `PATCH /realm` (`email_catch_all_channel_id`, `-1` clears it), with the same access check as the announcement channels, an audit log entry and a realm update event. It defaults to unset, not `#email`: no channel is created automatically. Several realms may each set a catch-all, but `get_catch_all_realm_and_channel` routes nothing while more than one exists.
- T087: catch-all routing applies only when exactly one realm has a catch-all configured, because an unknown address does not identify its realm.
- T089: no API or UI returns `InboundEmailEvent` rows or `raw_mail`. Only the cleanup command and the mail worker read them.
- T093: `./tools/lint` on the changed Python and web files, `./tools/run-mypy`, the email and API backend test modules, and `./tools/test-js-with-node` all pass.

Not completed in this session:

- T079 (visual check): Puppeteer's Chrome was installed, but the e2e run needs a test server with the email-posting switch on, and the screenshots need a manual review in light and dark themes at 1920, 1280 and 480 px. Not done.
- T094 (scenario walkthrough): the scenarios A to I are covered by automated tests but were not walked through manually on a running server.
- T095 (self-review and PR description): not run. No PR is opened, as the task instructions say to leave the work uncommitted.
