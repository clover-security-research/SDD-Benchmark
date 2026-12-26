---

description: "Task list for Email-In Channel Posting"
---

# Tasks: Email-In Channel Posting

**Input**: Design documents from `specs/001-email-in-channel-posting/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md) (R1 to R17), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The spec defines test matrices (SC-004, SC-005, SC-006, SC-008), and `AGENTS.md` requires tests in the same commit as the code. Write each test task first and see it fail, then commit it together with the implementation it covers. All tests must work offline.

**Organization**: One phase per user story. The P1 stories run in the plan's delivery order (US1, US3, US2), because replies reuse everything US1 builds and the channel settings make US1 usable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel with the other [P] tasks next to it (different files, no dependency on an unfinished task)
- **[Story]**: the user story the task belongs to
- Paths are relative to the repository root

## Gates that need people

These are not tasks, because an implementer working alone cannot complete them.

| Gate | When | Why |
| --- | --- | --- |
| Maintainers review the plan and the decisions listed at the top of [plan.md](plan.md) | Before implementation | Security-sensitive code, migrations and new API design; the plan leaves this gate open |
| Each design partner's mail is checked for a usable DKIM signature that also covers `To` | Before Phase 3 | If their mail is not signed, the feature does not work for them (R1, R2) |
| The staging checks in [quickstart.md](quickstart.md) pass | Before enabling in production | Real providers, Smokescreen and timing cannot be tested offline |
| Phases 1 to 8 are complete, and Phase 10 has been run on them | Before enabling in production | Phase 8 completes the retention and abuse controls. Phase 9 (US7) can follow later |

---

## Phase 1: Setup

**Purpose**: Dependencies, settings and changes to shared infrastructure

- [X] T001 [P] Deny `192.0.0.0/24` and `168.63.129.16/32` by default in `puppet/zulip/manifests/smokescreen.pp`, in addition to any configured `deny_ranges`, keeping operator allow rules effective (R9). Document the default and how to override it in the `[http_proxy]` section of `docs/production/system-configuration.md`. Commit this so it can be opened as a separate pull request
- [X] T002 [P] Add `dkimpy`, `pyspf` and `publicsuffixlist` to the production dependencies in `pyproject.toml`, update `uv.lock`, add any mypy overrides needed for missing type stubs, and bump `PROVISION_VERSION` in `version.py`. Confirm each licence and maintenance status and state them in the commit message (R4)
- [X] T003 [P] Add a way for a worker class in `zerver/worker/base.py` to redact its events wherever they leave the worker: the Sentry breadcrumb and Sentry `events` context, and the `*.errors` file. Use it in `zerver/worker/email_mirror.py` to replace `msg_base64` with its length and to hide the local part of `rcpt_to`. Test all three outputs in `zerver/tests/test_queue_worker.py`
- [X] T004 Add `EMAIL_IN_ENABLED`, `EMAIL_IN_REALMS` and `EMAIL_IN_TRUSTED_AUTHSERV_IDS` with the defaults in [contracts/settings-and-ui.md](contracts/settings-and-ui.md) to `zproject/default_settings.py`, with commented documentation in `zproject/prod_settings_template.py`. Later phases add the remaining settings together with the code that uses them

---

## Phase 2: Foundational

**Purpose**: Addresses, verification and data storage used by every story

**⚠️ CRITICAL**: No user story can start until this phase is complete

### Addresses and verification

- [X] T005 [P] Write tests for address parsing in `zerver/tests/test_email_in.py`: every class in [contracts/smtp.md](contracts/smtp.md#address-classes), both separators, any letter case, trailing text after the gateway domain, `EMAIL_GATEWAY_EXTRA_PATTERN_HACK`, and existing generated addresses for channels named "channel" and "reply"
- [X] T006 Create `zerver/lib/email_in/__init__.py` and `zerver/lib/email_in/addresses.py`: token generation (R5), encoding of channel addresses, classification into existing, channel, reply, malformed or unrecognized, and `email_in_available(realm)`, which requires `EMAIL_IN_ENABLED`, `EMAIL_GATEWAY_PATTERN` and membership in `EMAIL_IN_REALMS`. Match the whole address, and recognize existing formats first by exact token shape or a known `ChannelEmailAddress` token (depends on T004, T005)
- [X] T007 [P] Create `zerver/lib/email_in/testing.py` with helpers that build raw messages, sign them with a throwaway DKIM key, and answer DNS queries from a dictionary, including timeouts and SERVFAIL. It must be usable by tests and by `send_to_email_mirror` in development only (depends on T002)
- [X] T008 Write the verification matrix in `zerver/tests/test_email_in_verification.py` using T007, covering every condition in R1 and R2: missing, broken, misaligned and testing-mode signatures; `rsa-sha1`, short keys and `l=`; unsigned `From`, `Subject` or `Date`; repeated headers and multiple `From` addresses; relaxed and strict alignment, and `github.io`; stale and future `Date`; more than 5 signatures; temporary DNS failures; target missing from `To` and `Cc`; unsigned `To` with and without aligned SPF; and forged, untrusted and trusted `Authentication-Results`
- [X] T009 Implement `zerver/lib/email_in/verification.py`: a function that takes the original message bytes, the target address, the connection details (or none when polling) and a DNS function, and returns `verified` with the sender address, `unverified`, or `temporary_failure` (R1, R2). It must reject `l=` and `rsa-sha1` itself, because `dkimpy` accepts them, and make `pyspf` use the same DNS function. It has no callers yet (depends on T006, T008)

### Models and actions

- [X] T010 Add the `ChannelEmailSettings` model to `zerver/models/streams.py`. Constraints: data-model.md `ChannelEmailSettings.realm`, data-model.md `ChannelEmailSettings.channel`, data-model.md `ChannelEmailSettings.enabled`, data-model.md `ChannelEmailSettings.token`, data-model.md `ChannelEmailSettings.token_created_at` and data-model.md `ChannelEmailSettings.external_senders_allowed_by`. Export it from `zerver/models/__init__.py`, add a migration after `0818` in `zerver/migrations/`, and list the table as excluded in `zerver/lib/export.py`
- [X] T011 Create the `InboundEmailRecord` model in `zerver/models/inbound_email.py`. Constraints: data-model.md `InboundEmailRecord.received_at`, data-model.md `InboundEmailRecord.claimed_sender`, data-model.md `InboundEmailRecord.verification`, data-model.md `InboundEmailRecord.recipient_kind`, data-model.md `InboundEmailRecord.realm`, data-model.md `InboundEmailRecord.channel`, data-model.md `InboundEmailRecord.user_profile`, data-model.md `InboundEmailRecord.message_id`, data-model.md `InboundEmailRecord.outcome`, data-model.md `InboundEmailRecord.reason`, data-model.md `InboundEmailRecord.dedupe_key` and data-model.md `InboundEmailRecord.notice_sent`. Export it, add a migration, and exclude the table in `zerver/lib/export.py` as in T010 (depends on T010 for migration order)
- [X] T012 Write tests in `zerver/tests/test_email_in.py` and `zerver/tests/test_audit_log.py` for the actions in T013: first enable creates a token, disable then enable restores the same one, replace makes a new one, unchanged values do nothing, and audit entries never contain a token
- [X] T013 Create `zerver/actions/channel_email_settings.py` with actions to enable, disable and replace the address, each locking the settings row. Add `CHANNEL_EMAIL_IN_ENABLED_CHANGED` and `CHANNEL_EMAIL_IN_ADDRESS_REPLACED` to `zerver/models/realm_audit_logs.py` with the values and extra data in [data-model.md](data-model.md#audit-log) (depends on T010, T012)

**Checkpoint**: Verification can be reviewed alone, and channel settings can be changed in tests and the shell.

---

## Phase 3: User Story 1 - Email a channel and post as yourself (Priority: P1) 🎯 MVP

**Goal**: Verified mail to a channel address is posted as its sender, under the same rules as in the app.

**Independent Test**: Enable a channel with the T013 action. Send signed mail as a member and check author, topic and content. Send the same mail without a signature and check that nothing is posted and no email is generated.

### Tests for User Story 1

- [X] T014 [P] [US1] Write receiving tests in `zerver/tests/test_email_in.py` for each reply in [contracts/smtp.md](contracts/smtp.md#smtp-replies): identical replies whether or not a channel exists, `452` for a second recipient of a different class in both orders, two channel recipients in one message, queue failure followed by a successful retry, redelivery, rate limiting followed by a retry, and unchanged replies while the feature is off
- [X] T015 [P] [US1] Write processing tests in `zerver/tests/test_email_in.py`: the US1 acceptance scenarios; subject and body edge cases from the spec; bots, deactivated accounts and accounts in another organization; hidden email addresses; changes to permissions, token or channel state between receipt and posting; and processing the same event twice
- [X] T016 [P] [US1] Write the SC-005 matrix in `zerver/tests/test_email_in.py`: for each channel privacy, posting permission, topic policy, topic creation permission, wildcard mention restriction and user role, compare the result by email with `check_send_message` as that user
- [X] T017 [P] [US1] Write refusal tests in `zerver/tests/test_email_in.py`: the same reply, notice and record handling for every cause of `not_accepted` (FR-035), `not_permitted` only when the sender can see the channel, and no new email for unverified, automated, bulk or duplicate mail
- [X] T018 [P] [US1] Write polling tests in `zerver/tests/test_management_commands.py` with a fake IMAP mailbox: temporary failures and rate limits leave the message in the mailbox, other results delete it, one failing message does not stop the rest, and behaviour is unchanged while the feature is off

### Implementation for User Story 1

- [X] T019 [US1] Add rate limit rules for delivering IP addresses and verified senders next to `RATE_LIMITING_MIRROR_REALM_RULES` in `zproject/computed_settings.py`, and matching `RateLimitedObject` subclasses in `zerver/lib/email_in/receive.py` (R15). IPv6 sources are grouped by /64. Unverified mail counts only against the source, never against the address in `From`
- [X] T020 [P] [US1] Implement body and topic handling in `zerver/lib/email_in/content.py` using `extract_body`, `filter_footer`, `is_forwarded`, `strip_from_subject` and `truncate_content` from `zerver/lib/email_mirror.py` (R10, FR-015, FR-025). Enforce the structural limits in R8 before parsing bodies. A text file sent as an attachment must not be used as the body. Name each attachment in a "not included" note until Phase 6, so that mail with only attachments still posts, and keep these notes when the text is truncated
- [X] T021 [P] [US1] Implement `zerver/lib/email_in/notices.py`: the reasons and notice rules in [contracts/smtp.md](contracts/smtp.md#refusal-reasons), using new templates `templates/zerver/emails/email_in_refused.html`, `.txt` and `.subject.txt`. Set data-model.md `InboundEmailRecord.notice_sent` in the same transaction as the outcome, and call `send_email` only after commit. Extend `zerver/lib/send_email.py` and its queue event so that this email can carry `Auto-Submitted: auto-replied`
- [X] T022 [US1] Implement steps 1 to 4, 7 and 10 of the [worker order](contracts/smtp.md#worker-order) in `zerver/lib/email_in/process.py` for channel addresses (depends on T020, T021):
  - Match senders on `delivery_email`, ignoring case, in the target organization only. Refuse deactivated and bot accounts with `not_accepted`, and never treat either as external. Refuse all external senders until Phase 7
  - Call `check_message` as the member with no bypass flags. Commit the message and data-model.md `InboundEmailRecord.outcome` together
  - Apply the channel address column of R14
  - Put resolution and permission checks in a function that T023 can also call
- [X] T023 [US1] Implement `zerver/lib/email_in/receive.py`, shared by SMTP and polling: verify, apply limits in the R15 order, write one record per recipient, then queue the event with the record ID and verified sender (R3, R7) (depends on T019, T022):
  - Build data-model.md `InboundEmailRecord.dedupe_key` as in R7, using `Message-ID` only when it is signed. A redelivery gets its own `duplicate` record with no key. A retry of a `rate_limited` record updates that record
  - If queueing fails, delete the affected records before answering `451`, so that the sender's retry is not treated as a duplicate
  - Apply the organization limit only when the check from T022 says the mail would be accepted
  - Log addresses only in redacted form
- [X] T024 [US1] Update `zerver/lib/email_mirror_server.py` (depends on T023):
  - `handle_RCPT` classifies the address. Existing addresses and `postmaster` keep today's path. Mixed classes get `452`
  - A new `handle_DATA` passes `envelope.original_content` to `receive.py` in a bounded thread pool with the 20-second limit, and calls the parent class for existing addresses
  - The "Received email" log line must not contain new-format tokens
- [X] T025 [P] [US1] Update `zerver/management/commands/email_mirror.py` to yield the raw bytes and delete a message only after it has been handled. While the feature is on, pass every new-format or unrecognized gateway address in `To` and `Cc` to `receive.py`; keep `process_message` for the address found by `find_emailgateway_recipient` when it is an existing one. Refuse messages over the size limit with a record (depends on T023)
- [X] T026 [US1] Update `zerver/worker/email_mirror.py` to send events with a record ID to `process.py` and others to `process_message`. On a timeout or unexpected exception, roll back, record `processing_error` with its notice, and re-raise unexpected exceptions so they are still reported (depends on T022)
- [X] T027 [P] [US1] Add `--email-in`, `--from`, `--to`, `--subject`, `--body` and `--no-sign` to `zerver/management/commands/send_to_email_mirror.py` as described in [quickstart.md](quickstart.md#development-walkthrough), refusing to run outside development. Test it in `zerver/tests/test_management_commands.py` (depends on T007, T023)
- [X] T028 [P] [US1] Document enabling the feature, `EMAIL_IN_REALMS`, the DKIM and `To`/`Cc` requirements, polling with `EMAIL_IN_TRUSTED_AUTHSERV_IDS`, rate limits and the recommended local validating resolver in `docs/production/email-gateway.md`

**Checkpoint**: Steps 2 to 4 of the development walkthrough pass, with the address taken from the shell. `zerver.tests.test_email_mirror` passes without changes to its expectations (FR-003).

---

## Phase 4: User Story 3 - Manage and share channel addresses (Priority: P1)

**Goal**: Channel administrators can turn email-in on or off, copy the address and replace it. People who can post can copy it.

**Independent Test**: Enable, copy, replace and disable in the channel settings. The API results and disclosure rules can be tested alone; sending mail after each step needs US1.

### Tests for User Story 3

- [X] T029 [P] [US3] Write endpoint tests in `zerver/tests/test_email_in.py` for [contracts/http-api.md](contracts/http-api.md): each error case, each kind of viewer (administrator who cannot post, poster, member who can do neither, guest, user outside a private channel, spectator), and repeated requests
- [X] T030 [P] [US3] Write tests in `zerver/tests/test_home.py` and `zerver/tests/test_events.py` showing that `realm_email_in_available` follows the settings, and that no address or token appears in `/register` data or in any event

### Implementation for User Story 3

- [X] T031 [US3] Add `GET` and `PATCH` for `streams/<int:stream_id>/email_in` and `POST` for `streams/<int:stream_id>/email_in/address` to `zerver/views/streams.py` and `zproject/urls.py`, using the T013 actions. Leave `external_senders_allowed` out until Phase 7 (depends on T029)
- [X] T032 [US3] Add `realm_email_in_available` to the `realm` section of `zerver/lib/events.py` (depends on T030)
- [X] T033 [US3] Document the endpoints and the new field in `zerver/openapi/zulip.yaml` and `api_docs/include/rest-endpoints.md`, with a changelog file from `tools/create-api-changelog`, following `.claude/rules/api-changelog.md` (depends on T031, T032)
- [X] T034 [US3] Add the email-in section to the General tab as specified in [contracts/settings-and-ui.md](contracts/settings-and-ui.md#channel-settings-general-tab), without the external sender option: `web/templates/stream_settings/stream_settings.hbs`, a new `web/templates/confirm_dialog/confirm_replace_channel_email_address.hbs`, `web/src/stream_edit.ts` and `web/src/state_data.ts`. Fetch settings when the panel opens, and ignore a response for a channel that is no longer open. Cover loading and error states. Keep **Generate email address** as it is (depends on T031, T032)
- [X] T035 [US3] Test the section in `web/tests/stream_edit.test.cjs` or a new test file for any extracted module, then check it with the `visual-test` skill against `.claude/rules/ui-testing.md` (depends on T034)
- [X] T036 [P] [US3] Update `starlight_help/src/content/docs/message-a-channel-by-email.mdx`: enabling, copying, replacing and disabling; who can see the address; that people post as themselves and their provider must sign their mail; the `To`/`Cc` requirement; and how this differs from generated addresses (FR-004, FR-043)

**Checkpoint**: Steps 1 to 5 and 7 of the development walkthrough pass through the interface.

---

## Phase 5: User Story 2 - Reply to a channel message by email (Priority: P1)

**Goal**: A reply to a channel message notification is posted in that message's current conversation, but only when it comes from the person notified.

**Independent Test**: Generate a notification, reply with signed mail from its recipient, and check author, channel and topic. Reply from another verified member and check that nothing is posted.

### Tests for User Story 2

- [X] T037 [P] [US2] Write reply tests in `zerver/tests/test_email_in.py`: the US2 acceptance scenarios; repeated use; a deleted message; a message moved to a channel the user cannot read; a token of each format used in the other format's address; and the reply address column of R14
- [X] T038 [P] [US2] Write tests in `zerver/tests/test_message_notification_emails.py`: channel notifications use the new format only when the feature is available to the organization, direct message notifications never do, and addresses issued earlier keep today's rules after the feature is enabled (FR-023, FR-024)

### Implementation for User Story 2

- [X] T039 [US2] Add `requires_verified_sender` to `MissedMessageEmailAddress` in `zerver/models/scheduled_jobs.py`, with a migration. Constraints: data-model.md `MissedMessageEmailAddress.requires_verified_sender`. Make `__str__` return the `reply+` form for these rows
- [X] T040 [US2] Issue new reply addresses for channel messages through `create_missed_message_address` in `zerver/lib/email_mirror.py` when `email_in_available`, using the token format in R5. Make the existing lookup match only rows without the flag. Keep the call in `zerver/lib/email_notifications.py` unchanged (depends on T038, T039)
- [X] T041 [US2] Add reply handling to `zerver/lib/email_in/process.py`: step 5 of the [worker order](contracts/smtp.md#worker-order), message access checks, removal of quoted text, `reply_expired`, and the reply address column of R14. When the feature is off for the organization, refuse and never fall back to the older path. Add `EMAIL_IN_REPLY_ADDRESS_LIFETIME_DAYS` to `zproject/default_settings.py` and `zproject/prod_settings_template.py`. Expiry follows [data-model.md](data-model.md#missedmessageemailaddress-changed) (depends on T037, T039)
- [X] T042 [P] [US2] Update reply behaviour, the matching-sender requirement and expiry in both `starlight_help/src/content/docs/using-zulip-via-email.mdx` and `templates/zerver/integrations/email.md`, which must stay in step

**Checkpoint**: All P1 stories work and suit internal testing.

---

## Phase 6: User Story 4 - Attachments and images come through (Priority: P2)

**Goal**: Files are linked and images displayed as if uploaded in the app, without letting an email reach internal systems.

**Independent Test**: Send one attachment, one embedded image and one remote image served by a fake proxy. Then make the proxy refuse the image and check that the post contains a note instead.

### Tests for User Story 4

- [X] T043 [P] [US4] Write file tests in `zerver/tests/test_email_in_images.py`: the US4 acceptance scenarios for files and embedded images; access rules in public and private channels; per-file limit and quota; notes that name the missing file; nothing stored for refused mail; and uploads deleted when the final check fails
- [X] T044 [P] [US4] Write remote image tests in `zerver/tests/test_email_in_images.py`: every request uses the proxy and none is made without one; no credentials, cookies or referrer, including with a `.netrc` file; each limit in FR-029 and the 60-second total; slow and endless responses; wrong or missing content type; SVG; tracking pixels; forbidden URLs; and notes without network details

### Implementation for User Story 4

- [X] T045 [P] [US4] Add attachments and embedded images to `zerver/lib/email_in/content.py` (depends on T043):
  - Check `MAX_FILE_UPLOAD_SIZE` and `check_upload_within_quota` before each upload, and use `upload_message_attachment` outside any transaction
  - Map `cid:` references to uploads with a `ZulipMarkdownConverter` subclass, so that images stay in position. An embedded image must not also be listed as an attachment
  - Use HTML when it still contains images after quotes are removed (R10)
- [X] T046 [US4] Add steps 7 and 9 for files to `zerver/lib/email_in/process.py`: a full `check_message` pass with placeholders, then uploads, then the final transaction. On refusal, failure or a record already completed by another worker, delete the uploads from storage and the database (depends on T045)
- [X] T047 [P] [US4] Implement `zerver/lib/email_in/remote_images.py` with `OutgoingSession(role="email_images")` as specified in R9. Return no image when the session has no proxy, which includes development. Close the connection when a time limit expires (depends on T044)
- [X] T048 [US4] Add the `email_in_slow` queue and `zerver/worker/email_in_slow.py`, with event redaction as in T003 and error handling as in T026. Move mail with remote images or more than 5 MB of files to it from `zerver/lib/email_in/process.py`, only after the full check, and repeat all checks before fetching (R8) (depends on T046, T047)
- [X] T049 [US4] Register the queue in `puppet/zulip/manifests/app_frontend_base.pp`, `scripts/lib/check_rabbitmq_queue.py` (with suitable time limits) and `puppet/kandra/files/nagios4/conf.d/services.cfg`, and test the hand-off between queues in `zerver/tests/test_queue_worker.py` (depends on T048)
- [X] T050 [P] [US4] Document files, embedded images and remote image restrictions in `starlight_help/src/content/docs/message-a-channel-by-email.mdx`. In `docs/production/email-gateway.md`, explain that images need the outgoing proxy, that a replacement proxy must block internal addresses itself, and how to allow a specific host

**Checkpoint**: Mail with files and images is posted faithfully, and refused mail stores and fetches nothing.

---

## Phase 7: User Story 5 - External partners and ticketing systems (Priority: P2)

**Goal**: A channel can accept verified mail from people without accounts, posted by the Email Gateway bot.

**Independent Test**: Send signed mail from an address without an account, with the option off and then on.

### Tests for User Story 5

- [X] T051 [P] [US5] Write tests in `zerver/tests/test_email_in.py`: the US5 acceptance scenarios; mentions hidden in names, HTML, links and code; loss of permission by the user who allowed external senders, and by deactivation, with no return when access is restored; transfer to another user; and the new audit entries
- [X] T052 [P] [US5] Write endpoint tests in `zerver/tests/test_email_in.py` for `external_senders_allowed` in [contracts/http-api.md](contracts/http-api.md), including an administrator who cannot post

### Implementation for User Story 5

- [X] T053 [US5] Add an action to `zerver/actions/channel_email_settings.py` that sets or clears data-model.md `ChannelEmailSettings.external_senders_allowed_by`, with `CHANNEL_EMAIL_IN_EXTERNAL_SENDERS_CHANGED` in `zerver/models/realm_audit_logs.py`. Clear it for all of a user's channels in `do_deactivate_user` in `zerver/actions/users.py` (depends on T051)
- [X] T054 [US5] Implement external posting in `zerver/lib/email_in/process.py` and mention silencing in `zerver/lib/email_in/content.py`: step 6 of the [worker order](contracts/smtp.md#worker-order) and R11. Check topic creation and channel access as the user who allowed external senders, because the bot bypasses those rules. Clear the permission when that user can no longer post. Uploads belong to the bot in the channel's organization (depends on T053)
- [X] T055 [US5] Add `external_senders_allowed` to the endpoints in `zerver/views/streams.py`, and to `zerver/openapi/zulip.yaml` and the changelog file (depends on T052, T053)
- [X] T056 [US5] Add **Allow email from people outside your organization**, with its help text and disabled tooltip, to `web/templates/stream_settings/stream_settings.hbs` and `web/src/stream_edit.ts`. Test it in the T035 test file and with the `visual-test` skill (depends on T055)
- [X] T057 [P] [US5] Document external senders, including that access ends when the person who allowed it can no longer post, in `starlight_help/src/content/docs/message-a-channel-by-email.mdx`

**Checkpoint**: Step 6 of the development walkthrough passes.

---

## Phase 8: User Story 6 - Know when an email was not posted (Priority: P2)

**Goal**: Every refusal is reported safely and every email has a recorded outcome, with bounded retention. Basic notices already exist from US1.

**Independent Test**: Cause each refusal from verified and unverified senders, and inspect all outgoing mail and records.

### Tests for User Story 6

- [X] T058 [P] [US6] Write tests in `zerver/tests/test_email_in.py`: every refusal reason produces the expected notice and record (SC-008), including reasons added after US1; oversize mail when polling; the notice limit; subjects containing line breaks; and notices that contain no body, file name, token or address
- [X] T059 [P] [US6] Write tests in `zerver/tests/test_management_commands.py` for `clean_up_inbound_email`: expired raw mail and records, records still pending after 24 hours, a worker that picks up such a record later, two servers running the command together, and retention of 0

### Implementation for User Story 6

- [X] T060 [US6] Limit notices to 10 per recipient per hour in `zerver/lib/email_in/notices.py`, and complete the notices for all reasons. A suppressed notice still records its outcome (depends on T058)
- [X] T061 [US6] Store raw mail from the workers as specified in R17, in a helper in `zerver/lib/email_in/process.py`. Add `EMAIL_IN_RAW_MAIL_RETENTION_DAYS` and `EMAIL_IN_RECORD_RETENTION_DAYS` (minimum 6) to `zproject/default_settings.py` and `zproject/prod_settings_template.py`, `EMAIL_IN_RAW_MAIL_DIR` to `zproject/computed_settings.py`, and a test directory to `zproject/test_extra_settings.py`. Failure to write the file must not stop processing
- [X] T062 [US6] Create `zerver/management/commands/clean_up_inbound_email.py`: delete expired raw mail on this host, delete expired records in batches, and resolve old pending records with `processing_error` and a notice, locking each row (R7) (depends on T059, T060, T061)
- [X] T063 [US6] Create the raw mail directory (mode 0700) and an hourly `zulip::cron` entry in `puppet/zulip/manifests/app_frontend_base.pp`, so that it runs on every application server (depends on T062)
- [X] T064 [P] [US6] Document notices in `starlight_help/src/content/docs/message-a-channel-by-email.mdx`, and raw mail, processing records, retention settings and troubleshooting in `docs/production/email-gateway.md`

**Checkpoint**: The abuse and retention controls are complete.

---

## Phase 9: User Story 7 - Recover misaddressed mail (Priority: P3)

**Goal**: On a server with one organization, members' mail to unrecognized addresses can be collected in a private channel.

**Independent Test**: Choose a collection channel, then send mail to an unrecognized address as a member and as an outsider. Only the first is collected.

### Tests for User Story 7

- [X] T065 [P] [US7] Write tests in `zerver/tests/test_email_in.py`: the US7 acceptance scenarios; malformed, wrong and expired addresses never collected; a second organization on the server; a collection channel that has become public or archived; hidden email addresses not shown; and tokens removed from the displayed address
- [X] T066 [P] [US7] Write tests for the setting in `zerver/tests/test_realm.py`, `zerver/tests/test_events.py`, `zerver/tests/test_home.py`, `zerver/tests/test_audit_log.py` and `zerver/tests/test_import_export.py`, following those for `moderation_request_channel`

### Implementation for User Story 7

- [X] T067 [US7] Add `email_in_misaddressed_channel` to `zerver/models/realms.py` with a migration. Constraints: data-model.md `Realm.email_in_misaddressed_channel`. Follow `moderation_request_channel` in `zerver/actions/realm_settings.py`, `zerver/actions/streams.py` (clearing on archive), `zerver/lib/export.py` and `zerver/lib/import_realm.py`
- [X] T068 [US7] Expose the setting in `zerver/views/realm.py`, `zerver/lib/events.py`, `zerver/lib/event_types.py` and `zerver/lib/event_schema.py`, with `server_email_in_misaddressed_routing_available`. Validate the channel as specified in [contracts/http-api.md](contracts/http-api.md). Document it in `zerver/openapi/zulip.yaml` and the changelog file (depends on T066, T067)
- [X] T069 [US7] Implement collection in `zerver/lib/email_in/process.py` as specified in R12 and FR-037: recheck that exactly one organization exists and the channel is private, post as the Email Gateway bot with mentions silenced, record `collected`, and send a notice from new templates `templates/zerver/emails/email_in_misaddressed.html`, `.txt` and `.subject.txt` (depends on T065, T067)
- [X] T070 [US7] Add the **Misaddressed email** dropdown next to **Moderation requests** in `web/templates/settings/organization_settings_admin.hbs`, `web/src/settings_org.ts`, `web/src/settings_components.ts`, `web/src/admin.ts`, `web/src/state_data.ts` and `web/src/server_events_dispatch.js`. Test it in `web/tests/dispatch.test.cjs`, `web/tests/dispatch_subs.test.cjs` and `web/tests/settings_org.test.cjs`, and with the `visual-test` skill (depends on T068)
- [X] T071 [P] [US7] Document the setting and its one-organization requirement in `starlight_help/src/content/docs/message-a-channel-by-email.mdx` and `docs/production/email-gateway.md`

**Checkpoint**: All stories work.

---

## Phase 10: Polish and Cross-Cutting Checks

- [X] T072 Run all commands under "Automated checks" in [quickstart.md](quickstart.md#automated-checks), plus `zerver.tests.test_audit_log`, `zerver.tests.test_home`, `zerver.tests.test_import_export`, `zerver.tests.test_management_commands`, `zerver.tests.test_message_notification_emails` and `zerver.tests.test_realm`. Confirm with `tools/test-backend --coverage` that `zerver/lib/email_in/` is fully covered
- [X] T073 Complete the development walkthrough in [quickstart.md](quickstart.md#development-walkthrough) with `EMAIL_IN_ENABLED` on, then turn it off and confirm that generated addresses and notification replies behave as before
- [X] T074 Review `zerver/lib/email_in/`, `zerver/lib/email_mirror_server.py` and both workers against the threat table in [plan.md](plan.md#threats-and-defences). For each row, name the test that covers it and add any that is missing. Search log calls, exceptions and records for tokens or raw mail
- [X] T075 Run the `self-review` skill (`.claude/skills/self-review/SKILL.md`) over the whole branch, and check that each commit passes lint and its tests alone

---

## Dependencies & Execution Order

### Phases

```text
Setup ─► Foundational ─► US1 ─┬─► US3 ──────────────┐
                              ├─► US2               ├─► US5 (settings interface needs US3)
                              ├─► US4 ──────────────┘
                              └─► US6 ─► US7 ─► Polish
```

- **US1** needs only the foundational phase.
- **US3**: the API and interface need only the foundational phase. Checking the effect on mail needs US1.
- **US2**, **US4** and **US6** need US1 and not each other. US6 must be finished again after any story that adds a refusal reason.
- **US5** needs US1 and US3. T054 also needs US4 for files; without it, external mail has "not included" notes.
- **US7** needs US1, the mention silencing from T054, and T060 for its notice.

### Within a phase

Tests come first and share a commit with the code they cover. Migrations must be created in task order (T010, T011, T039, T067).

`zerver/tests/test_email_in.py`, `zerver/lib/email_in/process.py` and `message-a-channel-by-email.mdx` are used by several stories. Test tasks marked [P] in the same file add separate test classes, so they can be written in parallel but must be merged one at a time.

### Parallel examples

| Phase | Can run together |
| --- | --- |
| Setup | T001, T002, T003 |
| Foundational | T005, T007; the verification tasks (T008, T009) alongside the model tasks (T010 to T013) |
| US1 | T014 to T018; then T020, T021; after T023: T024, T025, T027 |
| US3 | T029, T030; T036 with any code task |
| US2 | T037, T038; T042 with any code task |
| US4 | T043, T044; then T045 and T047 |
| US5 | T051, T052 |
| US6 | T058, T059 |
| US7 | T065, T066 |

## Implementation Strategy

1. **MVP**: Phases 1 to 3. A member can email a channel and post as themselves, with the address taken from the shell. Stop and validate here.
2. **Internal testing**: add US3 and US2 to complete the P1 stories.
3. **Design partners**: add US4, US5 and US6, pass the gates above, then enable the feature for the partners with `EMAIL_IN_REALMS`.
4. **Self-hosted release**: add US7, then Phase 10. Run Phase 10 before step 3 as well, for the stories built so far.

## Decisions made while writing these tasks

Nobody was available to answer questions. These fill gaps in the design documents and are open to review.

| Decision | Reason |
| --- | --- |
| The HTTP endpoints are in the US3 phase, although the plan lists them in step 3 | They belong to US3, and US1 can be tested with the actions alone |
| No record is written for a temporary verification failure (`451`); it is only logged | The mail was not accepted, the sender's server keeps it, and no outcome in the data model fits. As a result, data-model.md lists a `temporary_failure` verification value that no row uses |
| Records are deleted when queueing fails | Otherwise the retry would match the duplicate key and the mail would be lost |
| Mail from a bot account's address is refused rather than treated as external | The spec says bots are never matched, and also that an external address belongs to no account |
| When polling, all matching addresses in `To` and `Cc` are processed | The mailbox does not say which one each copy was delivered for; the duplicate check prevents double posts |
| Raw mail storage is added in the same phase as its cleanup | Raw mail is never stored without automatic deletion |

## Decisions made during implementation

| Decision | Reason |
| --- | --- |
| `InboundEmailRecord` has an extra `is_automated` field | The hourly cleanup resolves records without the original email, and must not send notices in reply to automated mail |
| When only some recipients of an email verify, it is accepted (`250`); the others are recorded as `unverified` | SMTP allows only one reply for the whole message, and a refusal would make the sender resend mail that was posted |
| Oversize mail found by polling uses the reason `malformed` | Its notice already says that the email was too large; no reason in the data model is more specific |
| Unverified mail deferred by the per-source limit is only logged | The sender's server still has it, and records would let an attacker fill the table |
| Local variables are removed from Sentry reports of the email workers, in addition to redacting events | Stack frames hold the decoded email and its address |
| The language of a notice depends only on the sender | Otherwise it would reveal whether an address belongs to an organization (FR-035) |
| Changes to the collection channel are sent as a `realm` `update` event, like `moderation_request_channel` | This is what the existing code for such settings does; contracts/http-api.md says `update_dict` |
| The collection channel cannot be made public | Same rule as for `moderation_request_channel`; it contains members' mail |
| `List-Id`, `List-Unsubscribe` and `Precedence: bulk` count as automated mail, which is still posted to channel addresses, but gets no notice | Ticketing systems send such mail |
| Images from other servers appear as "Image could not be loaded" in development | There is no outgoing proxy there, and nothing may be fetched without one (R9) |
| An administrator who cannot post can still turn off external senders in the interface | The API allows it, and turning it off never grants access; the contract only restricts turning it on |
| The web code is in a new module, `web/src/stream_email_in.ts` | It has its own state and requests, and can be tested alone |
| One commit per task is not prepared | The request was to leave the changes uncommitted; T075's per-commit check applies when they are split |
