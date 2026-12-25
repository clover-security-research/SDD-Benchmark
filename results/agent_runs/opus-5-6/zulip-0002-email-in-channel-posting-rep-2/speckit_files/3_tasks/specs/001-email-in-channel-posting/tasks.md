# Tasks: Email-In Channel Posting

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The spec defines success by test suites (SC-004, SC-005, SC-007, SC-008), and `AGENTS.md` requires tests for all server changes. All tests run offline.

**Organization**: Tasks are grouped by user story, in priority order. Story 6 comes before Story 5 (both P3), following the plan's order of work.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with neighboring tasks (different files, no dependency on unfinished ones)
- **[Story]**: the user story the task serves
- "R7" and similar refer to sections of [research.md](research.md). Paths are relative to the repository root.
- Field rules live in `data-model.md` and are cited, not repeated.

## Conventions for every task

- Write the listed tests first and see them fail, but commit them together with the code that makes them pass. Every commit must pass lint and tests alone.
- Use the `/commit-message` skill for commits. Moves and refactors get their own commits.
- For API changes, run `tools/create-api-changelog` and use the `ZF-XXXXXX` name it generates in `zerver/openapi/zulip.yaml`. Never edit `API_FEATURE_LEVEL`.
- Log activity IDs and reasons only: never tokens, subjects, or content.

---

## Phase 1: Setup

**Purpose**: Dependencies and settings, with no behavior change.

- [ ] T001 Add `dkimpy`, `pyspf`, `authres`, and `tldextract` to `pyproject.toml` (with mypy overrides for any that lack types), update `uv.lock`, bump the minor `PROVISION_VERSION` in `version.py`, and run `./tools/provision`
- [ ] T002 [P] Add the seven settings from `contracts/server-settings.md` to `zproject/default_settings.py`, and documented entries to `zproject/prod_settings_template.py`
- [ ] T003 [P] Add the rate limit constants from R14, and the limit of 5 error emails per hour, to `zproject/computed_settings.py` beside `RATE_LIMITING_MIRROR_REALM_RULES`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The separate envelope fix, sender verification, storage, and operator tools.

**⚠️ CRITICAL**: No user story can begin until this phase is complete.

### Separate PR (R13)

- [ ] T004 In `zerver/lib/email_mirror_server.py`, make `ZulipMessageHandler` take recipients from `envelope.rcpt_tos` instead of the `X-RcptTo` header. Add a test to `zerver/tests/test_email_mirror.py` in which the sender supplies their own `X-RcptTo`. Keep this in its own commit, first on the branch, so that it can become a separate PR. Read `SECURITY.md`, and note in the handoff that maintainers should choose between public and private handling

### Sender verification

- [ ] T005 [P] Write `zerver/tests/test_email_authentication.py`, generating DKIM keys, signing messages, and faking DNS. Cover every forged-mail case under SC-004 in `quickstart.md`, plus: relaxed and strict alignment (`aspf=s`, `adkim=s`), `a.github.io` against `b.github.io`, expired signatures, RSA keys under 1024 bits, SPF `softfail`/`neutral`/`none`, temporary DNS failure with and without another proof, private peer addresses, and `Authentication-Results` that is topmost or not, matching or not, and from a trusted relay or not
- [ ] T006 Implement `zerver/lib/email_authentication.py` following R1, R2, and R15. Given raw bytes, envelope sender, peer IP (absent when polling), and destination address, return `verified`, `unverified`, or `temperror`, a detail string, and the single `From` address or none. Supply our own DNS functions to `pyspf` and `dkimpy`, construct `tldextract` for offline use, and enforce the 10-second overall limit (depends on T001, T002, T005)

### Storage

- [ ] T007 Add `ChannelEmailInSettings` to `zerver/models/streams.py`, export it from `zerver/models/__init__.py`, and create its migration in `zerver/migrations/`. Implement `data-model.md` `ChannelEmailInSettings.channel`, `ChannelEmailInSettings.realm`, `ChannelEmailInSettings.email_token`, `ChannelEmailInSettings.token_version`, `ChannelEmailInSettings.enabled`, `ChannelEmailInSettings.accept_outside_mail`, and `ChannelEmailInSettings.outside_mail_enabled_by`. Add its table to `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES` in `zerver/lib/export.py`
- [ ] T008 Create `zerver/models/email_in.py`, export its models from `zerver/models/__init__.py`, and create their migration in `zerver/migrations/`. Add both tables to the same lists in `zerver/lib/export.py`. Define the reason enum from `contracts/email-processing.md` here (depends on T007, which edits the same files). Implement:
  - `data-model.md` `InboundEmail.raw_message` and `InboundEmail.received_at`
  - `data-model.md` `EmailInActivity.inbound_email`, `EmailInActivity.received_at`, `EmailInActivity.completed_at`, `EmailInActivity.destination_type`, `EmailInActivity.realm`, `EmailInActivity.channel`, `EmailInActivity.token_version`, `EmailInActivity.reply_address`, `EmailInActivity.intended_address`, `EmailInActivity.sender_address`, `EmailInActivity.verification`, `EmailInActivity.verification_detail`, `EmailInActivity.user_profile`, `EmailInActivity.status`, `EmailInActivity.reason`, `EmailInActivity.message_id`, `EmailInActivity.error_email`, and `EmailInActivity.dedupe_key`
- [ ] T009 Create `zerver/lib/email_in.py` with helpers that record an outcome at receipt, and that move a row out of `pending` under `select_for_update`, enforcing the transitions for `data-model.md` `EmailInActivity.status`. Each outcome also writes one `email_mirror.log` line with the activity ID and reason. Start `zerver/tests/test_email_in.py` with tests that a finished row never changes and that no token or content is stored or logged (depends on T008)

### Operator tools

- [ ] T010 [P] Create `zerver/management/commands/clean_up_email_in.py` (R6): delete expired raw mail and activity, never delete raw mail with a pending delivery, handle a raw retention of 0, and mark rows pending for over an hour as failed. Schedule it hourly in `puppet/zulip/manifests/app_frontend_once.pp`. Test in `zerver/tests/test_email_in_commands.py` with mocked time (depends on T009)
- [ ] T011 Create `zerver/management/commands/email_in_activity.py` with the filters and `--show-raw` option from `contracts/server-settings.md`, with tests in `zerver/tests/test_email_in_commands.py` (depends on T009, T010)

### Preparation for safe rendering

- [ ] T012 [P] Add an `external_previews` option, default `True`, to `zerver/lib/markdown/__init__.py`, and pass it through `check_message`, `build_message_send_dict`, and `render_incoming_message` in `zerver/actions/message_send.py`. When off, uploaded images still render but external images, videos, and links get no preview (R10). Test in `zerver/tests/test_markdown.py`

**Checkpoint**: Mail can be verified and outcomes recorded. Nothing has changed for users.

---

## Phase 3: User Story 1 - Email a channel as myself (Priority: P1) 🎯 MVP

**Goal**: A verified email to a channel address posts as its sender, and a forged one never does.

**Independent Test**: With a `ChannelEmailInSettings` row created directly, a verified email from a member posts as that member. The same email unverified posts nothing.

### Tests for User Story 1

- [ ] T013 [P] [US1] Extend `zerver/tests/test_email_in.py` with: address parsing, including mixed case and near misses; every channel-address row in the decision order of `contracts/email-processing.md`; accounts in two organizations; deactivated users and bots; no email address revealed by an attributed post (FR-012); subject and body edge cases from the spec; duplicates, including a forged email reusing a genuine `Message-ID`; two channels in one email; a permission removed or token replaced between receipt and posting; and the feature being turned off with deliveries queued
- [ ] T014 [US1] Add the SC-005 matrix to `zerver/tests/test_email_in.py`: for each role and channel permission setting, including topic and mention restrictions, compare the email decision with `POST /messages` (depends on T013)
- [ ] T015 [P] [US1] Write `zerver/tests/test_email_in_server.py`: `RCPT` and `DATA` replies from `contracts/email-processing.md`; byte-identical refusals for unknown, disabled, archived, and private destinations; `452` for mixed legacy and new recipients; `451` for temporary failures and rate limits; DKIM checked on the original bytes; a supplied `X-RcptTo` ignored; and legacy mail unchanged with the feature on and off

### Implementation for User Story 1

- [ ] T016 [US1] In `zerver/lib/email_in.py`, build and parse `channel+<id>+<token>` addresses (R3). Require both the ID and `data-model.md` `ChannelEmailInSettings.email_token` to match the same channel, and parse nothing while `EMAIL_IN_ENABLED` is off. Extend `redact_email_address` in `zerver/lib/email_mirror.py` to cover both new address forms (depends on T009, T013)
- [ ] T017 [US1] Implement `evaluate_delivery` in `zerver/lib/email_in.py` for channel addresses, following the decision order in `contracts/email-processing.md`. Look accounts up only in the channel's organization, by `delivery_email`. Refuse all mail without a matching account until Story 5 (depends on T016, T006)
- [ ] T018 [US1] Add the four rate limits from R14 to `zerver/lib/email_in.py`, in the stated order. Consume the allowance once, at receipt; the worker's repeat of the decision must not consume it again. Test in `zerver/tests/test_email_in.py` that forged mail uses up neither a member's nor a channel's verified allowance (depends on T017, T003)
- [ ] T019 [P] [US1] Create `zerver/lib/email_in_content.py` (R8): enforce the MIME limits, and build topic and body with the existing `zerver/lib/email_mirror.py` helpers and the topic rules in `contracts/email-processing.md`. Name attachments and embedded images in the "Not included" line, and turn remote images into plain links, reporting whether there were any. Mail with attachments but no text posts that line until Story 4 (depends on T013)
- [ ] T020 [US1] Implement posting in `zerver/lib/email_in.py`: repeat `evaluate_delivery`, build the text, run `check_message` as a dry run, then in one transaction claim `data-model.md` `EmailInActivity.dedupe_key` (R9), send with `check_message` and `do_send_messages`, and set `data-model.md` `EmailInActivity.message_id` and `EmailInActivity.status`. Pass `external_previews=False` if any remote image became a link. Map permission, topic, and mention errors to their reasons (depends on T018, T019, T012)
- [ ] T021 [US1] Create `zerver/worker/email_in.py` for the `email_in` queue, with events holding only `activity_id`, `MAX_CONSUME_SECONDS = 120`, and its own errors and timeouts recorded as `failed` (R6). Add the queue to `puppet/zulip/manifests/app_frontend_base.pp`, `scripts/lib/check_rabbitmq_queue.py`, and `puppet/kandra/files/nagios4/conf.d/services.cfg`. Test in `zerver/tests/test_queue_worker.py`, including a redelivered event and an unexpected error (depends on T020)
- [ ] T022 [US1] Add one receipt function to `zerver/lib/email_in.py`, shared by SMTP and polling: evaluate every destination, record each outcome, and, only if something is accepted, store `data-model.md` `InboundEmail.raw_message` with its pending rows in a transaction and queue them after commit (depends on T021)
- [ ] T023 [US1] Connect `zerver/lib/email_mirror_server.py` to the receipt function (T022), handling `RCPT` and `DATA` as in `contracts/email-processing.md`. Verify `envelope.original_content` outside the event loop, with a cap on concurrency. Until Story 6, a verified sender whose mail is refused gets the `550` (depends on T022, T004, T015)
- [ ] T024 [US1] Update `zerver/management/commands/email_mirror.py` (R15) to fetch raw bytes, pass every new-format recipient in the chosen header to the receipt function (T022), leave a `temperror` in the mailbox for up to 24 hours, and keep legacy handling. Test in `zerver/tests/test_email_in_commands.py`, including that a retried email with several recipients posts once to each (depends on T022)
- [ ] T025 [US1] Extend `zerver/management/commands/send_to_email_mirror.py` with `--from`, `--to`, and a `--verified` option that works only in development. These use the receipt function (T022), need no DNS, and treat mail as unverified without `--verified`. Update its tests in `zerver/tests/test_management_commands.py` (depends on T022)
- [ ] T026 [P] [US1] In `docs/production/email-gateway.md`, document enabling the feature, sender verification for direct delivery, relays, Docker, and polling, plus rate limits, retention (including backups), and both commands

**Checkpoint**: Verified email posts as its sender. Addresses can only be created from the shell.

---

## Phase 4: User Story 2 - Manage and share a channel's address (Priority: P1)

**Goal**: Administrators turn email-in on or off, copy the address, and replace it.

**Independent Test**: Turn on email-in, copy the address, and post. Replace it and confirm that the old one is refused. Turn email-in off and confirm that the new one is too.

### Tests for User Story 2

- [ ] T027 [P] [US2] Write `zerver/tests/test_email_in_settings.py`: all three endpoints and every error in `contracts/rest-api.md`; the address hidden from anyone who cannot post, including administrators; identical errors for missing and invisible channels; audit log entries that hold no token; mail refused after replacement and after turning off; the address unchanged by a rename; and no token in `POST /register` data or any event
- [ ] T028 [P] [US2] Write `web/tests/stream_email_in.test.cjs` for what each kind of user sees in the table in `contracts/ui.md`, and for load and save failures

### Implementation for User Story 2

- [ ] T029 [US2] Create `zerver/actions/email_in.py` to turn email-in on or off and to replace the address, creating the row when first needed. Update `data-model.md` `ChannelEmailInSettings.enabled`, `ChannelEmailInSettings.email_token`, and `ChannelEmailInSettings.token_version`. Log to `RealmAuditLog` as that document describes, adding `CHANNEL_EMAIL_IN_ADDRESS_REPLACED` to `zerver/models/realm_audit_logs.py` (depends on T027)
- [ ] T030 [US2] Create the three endpoints in `zerver/views/email_in.py` and `zproject/urls.py` as in `contracts/rest-api.md`, using `access_stream_by_id` and existing permission checks. Leave out the `accept_outside_mail` parameter until Story 5, and return `accept_outside_mail: false` and `outside_mail_status: "off"` (depends on T029, T016)
- [ ] T031 [US2] Add `server_email_in_enabled` to `zerver/lib/events.py`, true only if `EMAIL_GATEWAY_PATTERN` is also set, and update the expected keys in `zerver/tests/test_home.py`
- [ ] T032 [US2] Document the endpoints and the register field in `zerver/openapi/zulip.yaml`, with examples in `zerver/openapi/python_examples.py` and an entry in `api_docs/unmerged.d/`. Link the endpoints from `api_docs/include/rest-endpoints.md` (depends on T030, T031)
- [ ] T033 [US2] Create `web/src/stream_email_in.ts` and `web/templates/stream_settings/channel_email_in.hbs` as in `contracts/ui.md`, without the outside-mail controls. Include the block in `web/templates/stream_settings/stream_settings.hbs`, load its state from `web/src/stream_edit.ts`, add the field to `web/src/state_data.ts`, and refresh it where `update_channel_email_section` is called (depends on T030, T031, T028)
- [ ] T034 [US2] Check the block with the `/visual-test` skill and `.claude/rules/ui-testing.md`, covering every item under "States to check" in `contracts/ui.md`. Fix problems in `web/src/stream_email_in.ts`, `web/templates/stream_settings/channel_email_in.hbs`, and `web/styles/subscriptions.css` (depends on T033)
- [ ] T035 [P] [US2] Read `docs/documentation/helpcenter.md`, then update `starlight_help/src/content/docs/message-a-channel-by-email.mdx` with posting as yourself, managing the address, why mail may fail verification, and how this differs from generated addresses. Update `starlight_help/src/content/docs/using-zulip-via-email.mdx` and `templates/zerver/integrations/email.md` together

**Checkpoint**: First usable version (MVP). Text only; refusals are reported by SMTP error.

---

## Phase 5: User Story 3 - Reply to a channel message by email (Priority: P2)

**Goal**: A notified user replies by email, and the reply lands as them in the message's current topic.

**Independent Test**: Reply to a channel notification from the recipient's address and confirm that it posts in the right topic. Reply from another account and confirm that it is refused.

### Tests for User Story 3

- [ ] T036 [P] [US3] Add reply tests to `zerver/tests/test_email_in.py`: the wrong or a forged sender; a message moved, moved out of reach, or deleted; lost access; a third reply after 60 days; expiry, and a changed validity period applied to addresses already issued; automatic replies dropped; quoted text removed; a legacy address for a channel named "reply"; and `rt` addresses refused once the feature is off
- [ ] T037 [P] [US3] In `zerver/tests/test_message_notification_emails.py`, test `Reply-To` with the feature on and off, for channel and direct messages. Confirm that each notification has its own token and that nothing else in the email changes

### Implementation for User Story 3

- [ ] T038 [US3] Make `create_missed_message_address` in `zerver/lib/email_mirror.py` issue an `rt` token for channel messages when the feature is on, and an `mm` token otherwise, following `data-model.md` `MissedMessageEmailAddress.email_token`. Update the `Reply-To` logic in `zerver/lib/email_notifications.py` only where needed (depends on T037)
- [ ] T039 [US3] Add reply addresses to parsing and `evaluate_delivery` in `zerver/lib/email_in.py` (R4): check the sender against the notified user, check expiry from `data-model.md` `MissedMessageEmailAddress.timestamp`, and find the current channel and topic after `access_message`. Set `data-model.md` `EmailInActivity.reply_address`. Post to the message's current topic (depends on T036, T038)
- [ ] T040 [P] [US3] Update the reply sections of `starlight_help/src/content/docs/email-notifications.mdx` and `starlight_help/src/content/docs/using-zulip-via-email.mdx`, keep `templates/zerver/integrations/email.md` in step, and document `EMAIL_IN_REPLY_ADDRESS_VALIDITY_DAYS` in `docs/production/email-gateway.md`

**Checkpoint**: Email is two-way for channel messages.

---

## Phase 6: User Story 4 - Bring attachments and images through (Priority: P2)

**Goal**: Attachments, embedded images, and public remote images arrive with the message, and the server never contacts an unapproved internal address.

**Independent Test**: Send a PDF, an embedded image, and a public image, and confirm that all three appear. Send an image address on a private network and confirm that no connection is attempted.

### Tests for User Story 4

- [ ] T041 [P] [US4] Write `zerver/tests/test_email_in_images.py`, asserting on attempted connections. Cover every SC-007 case in `quickstart.md`, and: multicast, URLs with user information, other schemes and ports, redirect limits, no `Referer` or cookies, size and time limits, more than 20 images, SVG, mislabeled and oversized images, approved hosts (including loopback, link-local, and `CORPORATE_ENABLED`), and connections through a proxy
- [ ] T042 [P] [US4] Add content tests to `zerver/tests/test_email_in.py`: attachments under in-app access rules; embedded images shown once, referenced or not; files over the size limit or quota named in the note; attachments with no text; and nothing uploaded or fetched for any refused email (FR-014)

### Implementation for User Story 4

- [ ] T043 [P] [US4] In a commit with no behavior change, move the size check from `upload_file_backend` in `zerver/views/upload.py` to a shared helper in `zerver/lib/upload/__init__.py`
- [ ] T044 [US4] Add uploads to `zerver/lib/email_in_content.py` (R8): choose the text or HTML part, map `cid:` images to uploads with a `ZulipMarkdownConverter` subclass, and add unreferenced files at the end. Check size and quota, and name omitted files. In `zerver/lib/email_in.py`, upload only after the dry run succeeds (depends on T043, T042)
- [ ] T045 [US4] Implement `zerver/lib/email_in_images.py` following all seven steps of R7, with an `OutgoingSession` subclass that connects only to the checked IP address (depends on T041)
- [ ] T046 [US4] Fetch remote images for attributed posts only, in `zerver/lib/email_in.py` and `zerver/lib/email_in_content.py`, after the dry run: at most 20 per email, 5 at a time. Drop tracking pixels without a request. Replace failures with links, and then send with `external_previews=False`. Confirm that posting stays within the worker's time limit (depends on T044, T045)
- [ ] T047 [P] [US4] Document image limits, `EMAIL_IN_APPROVED_INTERNAL_IMAGE_HOSTS`, its Smokescreen requirement, and proxy-only DNS in `docs/production/email-gateway.md`. Add attachments and images to `starlight_help/src/content/docs/message-a-channel-by-email.mdx`

**Checkpoint**: Emails arrive with their files and images.

---

## Phase 7: User Story 6 - Learn why an email was not posted (Priority: P3)

**Goal**: A verified sender whose email fails gets a reason and their original text, and learns nothing about channels they cannot see.

**Independent Test**: Trigger each failure as a verified member, a verified outsider, and an unverified sender, and compare the responses.

### Tests for User Story 6

- [ ] T048 [P] [US6] Write `zerver/tests/test_email_in_errors.py`: each reason in `contracts/email-processing.md`; general emails identical, apart from the address, for private and made-up channels; none to unverified senders or for automated mail; the hourly limit; the 10,000-character cut; required headers; and an expired reply address whose channel the user can no longer see
- [ ] T049 [P] [US6] In `zerver/tests/test_email_in_server.py`, test that a verified sender whose mail is refused gets `250` whether or not the address exists, and that unverified mail still gets `550`

### Implementation for User Story 6

- [ ] T050 [P] [US6] Add an option to `build_email` and `send_email` in `zerver/lib/send_email.py` that sets `Auto-Submitted: auto-replied`, with a test in `zerver/tests/test_email_notifications.py`
- [ ] T051 [US6] Create `zerver/lib/email_in_errors.py` and `templates/zerver/emails/email_in_error.html`, `.txt`, and `.subject.txt` (R11). Name the channel only if the sender passes `access_stream_by_id` with `require_content_access=False`. Queue through `email_senders`, and set `data-model.md` `EmailInActivity.error_email` (depends on T050, T048)
- [ ] T052 [US6] Send error emails from both the receipt function and the worker in `zerver/lib/email_in.py`. At receipt, take the original text from the message in memory, since refused mail is not stored. In `zerver/lib/email_mirror_server.py`, return `250` when an error email is due, including when the hourly limit suppresses it (depends on T051, T049)
- [ ] T053 [P] [US6] Explain error emails, and why some senders get none, in `starlight_help/src/content/docs/message-a-channel-by-email.mdx` and `docs/production/email-gateway.md`

**Checkpoint**: Verified senders always learn what happened.

---

## Phase 8: User Story 5 - Let outside senders into a channel (Priority: P3)

**Goal**: A channel can accept mail from people without accounts, shown as gateway posts.

**Independent Test**: Email a channel from an address with no account, with the option off and then on.

### Tests for User Story 5

- [ ] T054 [P] [US5] Add gateway post tests to `zerver/tests/test_email_in.py`: off by default; verified and unverified labels; a display name that imitates a member; markup in the sender address; user, group, and wildcard mentions silent, including after re-rendering; no remote requests or external previews; unverified mail claiming a member's address refused; and mail refused once the enabling user is deactivated or cannot post
- [ ] T055 [P] [US5] Add outside-mail tests to `zerver/tests/test_email_in_settings.py`: all three statuses, turning it on without permission to post, turning it on again as another administrator, and audit log entries
- [ ] T056 [P] [US5] Add the outside-mail checkbox and "Turn on again" warning to `web/tests/stream_email_in.test.cjs`

### Implementation for User Story 5

- [ ] T057 [P] [US5] Add `silence_mentions` to `zerver/lib/mention.py` (R10), with tests in a new `zerver/tests/test_silence_mentions.py` for every mention form, including mentions in code blocks
- [ ] T058 [US5] Add outside mail to `zerver/actions/email_in.py` and `zerver/views/email_in.py`, following the rules for `data-model.md` `ChannelEmailInSettings.accept_outside_mail` and `ChannelEmailInSettings.outside_mail_enabled_by`. Share one helper in `zerver/lib/email_in.py` for whether outside mail is currently accepted. Document the parameter in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/` (depends on T055)
- [ ] T059 [US5] Add gateway posts to `evaluate_delivery` and posting in `zerver/lib/email_in.py`, sent by the Email Gateway bot in the format in `contracts/email-processing.md`, with silent mentions, remote images as links, and `external_previews=False` (depends on T057, T058, T054)
- [ ] T060 [US5] Add the checkbox and warning to `web/src/stream_email_in.ts` and `web/templates/stream_settings/channel_email_in.hbs`, then repeat the checks in T034 for them (depends on T058, T056)
- [ ] T061 [P] [US5] Document outside mail and its risks in `starlight_help/src/content/docs/message-a-channel-by-email.mdx`

**Checkpoint**: Partners and ticketing systems can post without accounts where allowed.

---

## Phase 9: User Story 7 - Recover misaddressed mail (Priority: P3)

**Goal**: On a server with one organization, misaddressed mail can go to a designated private channel.

**Independent Test**: Designate a channel and send mail to a misspelled address; it arrives there. Add a second organization and repeat; it is refused.

### Tests for User Story 7

- [ ] T062 [P] [US7] Add routing tests to `zerver/tests/test_email_in.py`: unset, public, and archived channels; a second organization, whether active or deactivated, against a changed-subdomain placeholder; unknown but well-formed channel, reply, and legacy addresses never routed; token-like parts redacted; automated mail dropped; and unverified mail claiming a member's address refused
- [ ] T063 [P] [US7] Add setting tests, modeled on those for `moderation_request_channel`, to `zerver/tests/test_realm.py`, `zerver/tests/test_events.py`, `zerver/tests/test_audit_log.py`, `zerver/tests/test_import_export.py`, and `zerver/tests/test_home.py`
- [ ] T064 [P] [US7] Add `RCPT` tests for the catch-all being available and unavailable to `zerver/tests/test_email_in_server.py`

### Implementation for User Story 7

- [ ] T065 [US7] Add `data-model.md` `Realm.email_catch_all_channel` to `zerver/models/realms.py` with a migration in `zerver/migrations/`, and remap it in `zerver/lib/import_realm.py`. Clear it on archive in `zerver/actions/streams.py`, following `moderation_request_channel`
- [ ] T066 [US7] Add a helper to `zerver/lib/email_in.py` for whether the server has exactly one organization, as R12 defines it (depends on T062)
- [ ] T067 [US7] Accept `email_catch_all_channel_id` in `zerver/views/realm.py` and `zerver/actions/realm_settings.py`, and add it with `server_email_catch_all_available` to `zerver/lib/events.py`, `zerver/lib/event_types.py`, and `zerver/lib/event_schema.py`. Document both in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/` (depends on T065, T066, T063)
- [ ] T068 [US7] Add catch-all routing to `zerver/lib/email_in.py` and `RCPT` handling to `zerver/lib/email_mirror_server.py` (R12), treating these recipients as new-format for the `452` rule. Set `data-model.md` `EmailInActivity.intended_address`, and show it in the gateway post (depends on T065, T066, T059, T064)
- [ ] T069 [US7] Add the "Misaddressed email" dropdown from `contracts/ui.md` to `web/templates/settings/organization_settings_admin.hbs`, `web/src/settings_org.ts`, `web/src/settings_components.ts`, `web/src/admin.ts`, `web/src/state_data.ts`, and `web/src/server_events_dispatch.js`, with tests in `web/tests/dispatch.test.cjs` and `web/tests/lib/events.cjs`. Check it with the `/visual-test` skill (depends on T067)
- [ ] T070 [P] [US7] Document the catch-all, and why it needs a server with a single organization, in `docs/production/email-gateway.md` and `starlight_help/src/content/docs/message-a-channel-by-email.mdx`

**Checkpoint**: All stories work.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T071 [P] Add rollout guidance to `docs/production/email-gateway.md`: testing each partner's mail system on staging with `email_in_activity`, and what happens when the feature is turned off again
- [ ] T072 Run every command under "Automated checks" in `quickstart.md`, plus `zerver.tests.test_email_in_commands` and `zerver.tests.test_email_in_errors`. Run the new backend modules with `--coverage` and close any gaps in `zerver/lib/email_in*.py`, `zerver/lib/email_authentication.py`, `zerver/actions/email_in.py`, `zerver/views/email_in.py`, and `zerver/worker/email_in.py`
- [ ] T073 Carry out all 12 manual scenarios in `quickstart.md`, and correct that file if any step is wrong (depends on T072)
- [ ] T074 Run the `/self-review` skill on the branch, and fix problems in the commit that introduced them (depends on T073)
- [ ] T075 Draft the PR description with the `/pr-description` skill. List what needs human approval: the five decisions at the end of `research.md`, the spec's departures from the PRD, a security review of `zerver/lib/email_authentication.py` and `zerver/lib/email_in_images.py`, and the migrations. Do not mark these as approved (depends on T074)

---

## Dependencies & Execution Order

### Phases

```text
Setup ─> Foundational ─> US1 ─┬─> US2 ─> US5 ─> US7
                              ├─> US3
                              ├─> US4
                              └─> US6
All shipped stories ─> Polish
```

- **US1** blocks every other story: it provides the decision function, worker, and entry points.
- **US2** needs US1 to show mail being accepted and refused. The MVP is both together.
- **US3, US4, and US6** each need only US1. Their tests can create settings rows directly.
- **US5** needs US2, whose endpoints and settings block it extends.
- **US7** needs the gateway posts from US5.
- **Polish** needs every story being shipped.

US3 to US7 all edit `zerver/lib/email_in.py`, so developers working at the same time should expect small merge conflicts there. A single developer should follow the phases in order.

### Within a story

Tests come first, then storage and actions, processing or endpoints, web app, and documentation. A documentation task marked [P] can be drafted early, but should be checked against the finished behavior.

## Parallel Examples

- **Setup**: T002 and T003
- **Foundational**: T005, T007, and T012
- **US1**: T013 and T015; then T019 alongside T016 to T018
- **US2**: T027 and T028; T035 alongside T033
- **US3**: T036 and T037
- **US4**: T041, T042, and T043; then T045 alongside T044
- **US6**: T048, T049, and T050
- **US5**: T054, T055, T056, and T057
- **US7**: T062, T063, and T064

## Implementation Strategy

### MVP first

Complete Setup, Foundational, US1, and US2, then stop and run manual scenarios 1 to 4 and 12 from `quickstart.md`. US1 alone is testable but not usable, because addresses could only be created from the shell. With `EMAIL_IN_ENABLED` off by default, this can be merged and tried on staging with design partners' mail systems. That is the earliest chance to learn whether genuine mail passes verification (SC-002).

### Then one story at a time

US3, US4, US6, US5, US7. Each can ship alone once the stories it depends on are done.

## Decisions Made While Writing Tasks

Nobody was available to ask. These fill small gaps in the design documents:

1. **Rate limits are consumed once, at receipt.** The contract has the worker repeat steps 4 to 12, which include rate limits; consuming twice would halve every allowance (T018).
2. **`send_to_email_mirror` also gets `--to`.** The quickstart lists only `--from` and `--verified`, but scenarios 3, 5, 6, 10, and 11 need a chosen address (T025).
3. **Two more test files**, `test_email_in_errors.py` and `test_email_in_commands.py`, so that work on them does not conflict with `test_email_in.py`.
4. **The third migration moves to US7**, so that the `Realm` column is not added before anything uses it (T065).
5. **A suppressed error email still gets `250`.** Otherwise the SMTP reply would change once the hourly limit was reached (T052).
