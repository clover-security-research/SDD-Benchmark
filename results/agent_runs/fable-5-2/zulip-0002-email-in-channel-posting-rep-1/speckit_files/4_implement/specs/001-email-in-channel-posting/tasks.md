---

description: "Task list for Email-In Channel Posting (Inbound Mail Gateway)"
---

# Tasks: Email-In Channel Posting (Inbound Mail Gateway)

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec measures SC-004 to SC-008 by named test suites, the plan lists tests for every commit, and `AGENTS.md` requires tests in the same commit as the code they cover. Test tasks therefore follow the implementation tasks they belong with, and are committed together with them; this is not a test-first (TDD) ordering.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Paths are relative to the repository root and follow the existing Zulip layout in plan.md ("Project Structure"): server code in `zerver/`, settings and routes in `zproject/`, web app in `web/`, email templates in `templates/zerver/emails/`, help center in `starlight_help/src/content/docs/`, production docs in `docs/production/`.

References used in task descriptions:

- `R<n>` is a decision in [research.md](research.md).
- `data-model.md` `Entity.field` is the canonical definition of a field in [data-model.md](data-model.md). Tasks cite it instead of repeating its constraints.
- "inbound-mail contract", "REST contract" and "web UI contract" are [contracts/inbound-mail.md](contracts/inbound-mail.md), [contracts/rest-api.md](contracts/rest-api.md) and [contracts/web-ui.md](contracts/web-ui.md).
- "plan commit N" is item N of the "Commit sequence" in [plan.md](plan.md).

Rules that apply to every task (from `AGENTS.md` and `.claude/rules/`):

- Migrations take the next free number in `zerver/migrations/` at the time they are written, and go in the commit that adds the model or field.
- Every API change gets an OpenAPI entry in `zerver/openapi/zulip.yaml` and a changelog file created by `tools/create-api-changelog`; `API_FEATURE_LEVEL` is not edited by hand.
- Run `./tools/lint` on changed files and the named test modules before each commit.
- No routing token, reply token, message body, or attachment name may appear in any log line, audit row, SMTP reply, or error text (FR-043).

## Decisions made while generating these tasks

Nobody was available to answer questions. These choices were made here and should be reviewed with the plan's "Decisions needing maintainer confirmation".

1. **Tests are included**, for the reasons given above.
2. **Phase order follows the spec (US1, then US2), not the plan's commit order (US2 backend first).** To keep each P1 story independently testable, the parts both need (server switch, `ChannelInboundEmailAddress` model, its actions, address parsing, `RCPT` handling) are in Phase 2. Plan commit 3 is therefore split: model, audit event types and actions land in Phase 2; the three channel endpoints land in Phase 4 (US2) as their own commit. US1 tests enable email-in by calling the action directly.
3. **Sender verification and `InboundEmailLog` are in US1**, the earliest story that uses them. US5 and US6 depend on US1 for that reason.
4. **Inbound rate limits and the message size limit (plan commit 10, FR-041, FR-042) are the first tasks of the US5 phase.** They have no user story of their own, the plan sequences them directly before notices, and US5 scenario 1 needs the "rate limited" and "too large" refusals to exist.
5. **Daily cleanup is a new management command**, `zerver/management/commands/purge_email_in_data.py`, with a daily cron entry. The plan says "existing daily cleanup command", but the existing daily jobs (`delete_old_unclaimed_attachments`, `archive_messages`, `soft_deactivate_users`) each have a single unrelated purpose.
6. **The trusted authserv-id mode (R3, plan decision 3) is in the final phase** as one droppable task, as the plan asks.
7. **The inbound email log endpoint (FR-044, plan commit 13) and production documentation (plan commit 14) are in the final phase**, since they serve all stories.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settle the one open technical question and confirm a clean baseline.

- [X] T001 Resolve R2: add `authheaders` to `pyproject.toml`, run `uv lock`, and confirm that the resolved version works with the pinned `dnspython` and exposes SPF, DKIM, and relaxed-alignment results usable from `zerver/lib/email_in/sender_verification.py`. If it does not fit, use `dkimpy` + `pyspf` instead and record the choice in the commit message. Do not commit the dependency alone; it lands with T017 (plan commit 5)
- [X] T002 [P] Run `./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_message_notification_emails` and confirm they pass before any change, so later failures in `zerver/tests/test_email_mirror.py` are attributable

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The server switch, the channel address entity, and address recognition at the gateway. Every user story needs these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Extract the subject-to-topic logic of `process_stream_message` into a helper in `zerver/lib/email_mirror.py`, with no behavior change and existing tests in `zerver/tests/test_email_mirror.py` passing unmodified (plan commit 1; a pure refactor commit)
- [X] T004 Add `EMAIL_IN_ENABLED` per data-model.md "Settings" to `zproject/default_settings.py` and document it in `zproject/prod_settings_template.py`; add a single helper in `zerver/lib/email_in/__init__.py` that reports the feature as enabled only when `EMAIL_IN_ENABLED` is true and `EMAIL_GATEWAY_PATTERN` is set (R17), for every later code path to call
- [X] T005 Expose `server_email_in_enabled` in the `/register` response in `zerver/lib/events.py`, document it in `zerver/openapi/zulip.yaml` with a `tools/create-api-changelog` entry, add it to `web/src/state_data.ts`, and update `zerver/tests/test_home.py` and `zerver/tests/test_events.py` (plan commit 2, with T004; REST contract "POST /json/register")
- [X] T006 Add the `ChannelInboundEmailAddress` model in `zerver/models/streams.py` with its migration in `zerver/migrations/`, defining fields exactly as data-model.md `ChannelInboundEmailAddress.realm`, `ChannelInboundEmailAddress.channel`, `ChannelInboundEmailAddress.email_token`, `ChannelInboundEmailAddress.enabled`, `ChannelInboundEmailAddress.date_created`, and `ChannelInboundEmailAddress.token_last_rotated`; mark the table as not exported in `zerver/lib/export.py` (R6)
- [X] T007 [P] Add `CHANNEL_EMAIL_IN_ENABLED`, `CHANNEL_EMAIL_IN_DISABLED`, and `CHANNEL_EMAIL_IN_TOKEN_REGENERATED` to `AuditLogEventType` in `zerver/models/realm_audit_logs.py` per data-model.md "Changed model: `RealmAuditLog` event types"
- [X] T008 Implement enable, disable, and regenerate actions in `zerver/actions/channel_email_in.py`, following the rules and state transitions of data-model.md `ChannelInboundEmailAddress` (row created on first enable, token kept on disable, `ChannelInboundEmailAddress.email_token` replaced and `ChannelInboundEmailAddress.token_last_rotated` set on regenerate, in one transaction), each writing a `RealmAuditLog` row whose `extra_data` has no token (depends on T006, T007)
- [X] T009 Create `zerver/tests/test_email_in.py` with tests for the T008 actions: state transitions, one row per channel, token uniqueness and shape per data-model.md `ChannelInboundEmailAddress.email_token`, audit rows without tokens, and old token no longer stored after regenerate (same commit as T006 to T008)
- [X] T010 Implement `zerver/lib/email_in/addresses.py`: encode a channel address per the "Address rendering" rule of data-model.md `ChannelInboundEmailAddress`; classify a recipient local part by rules 1 to 6 of the inbound-mail contract "Address grammar"; look up a channel address by channel id only, compare with `hmac.compare_digest` against the stored token or a fixed dummy, and raise one exception with one constant text for every failure (switch off, unknown id, wrong token, archived channel) with the same number of queries in each case (R4, R5, FR-005)
- [X] T011 Extend `redact_email_address` in `zerver/lib/email_mirror.py` to redact the token of `channel+<id>+<token>` and `reply+<token>` shapes, with a test in `zerver/tests/test_email_mirror.py`
- [X] T012 Use `zerver/lib/email_in/addresses.py` from `validate_to_address` in `zerver/lib/email_mirror.py` and `handle_RCPT` in `zerver/lib/email_mirror_server.py`, so that rule 3 addresses get the `RCPT TO` replies of the inbound-mail contract (constant `550 5.1.1 Bad destination mailbox address` with no address or exception detail appended), are tried before legacy decoding, and are never retried under rules 4 or 5; in `process_message` in `zerver/lib/email_mirror.py`, route accepted rule 3 mail to an entry point in `zerver/lib/email_in/process.py` that at this stage discards it as unverified (plan commit 4; depends on T010)
- [X] T013 Add tests for T010 and T012 in `zerver/tests/test_email_in.py` and `zerver/tests/test_email_mirror.py`: `+` and `.` separators and case; wrong token and unknown id give byte-identical SMTP replies and equal query counts; archived channel; rule 3 shapes ignored when the switch is off; nothing posted for accepted mail; legacy `ChannelEmailAddress` and `mm` address tests pass with `EMAIL_IN_ENABLED` both on and off (FR-017)

**Checkpoint**: The switch exists, a channel can be given an address by an action, and the gateway recognizes the address without yet posting anything.

---

## Phase 3: User Story 1 - Email a channel and have it appear as me (Priority: P1) 🎯 MVP

**Goal**: A verified email from a user who may post in a channel appears in that channel as that user, in the topic named by the subject. Forged, unverifiable, unknown, or unpermitted senders post nothing.

**Independent Test**: Enable email-in for a channel (action from T008 or the UI from US2), send a fixture with `./manage.py send_to_email_mirror --rcpt-to=<address> --verified-from-domain=<domain>` from a user allowed to post, and confirm the message appears under that user in the subject's topic. Repeat without `--verified-from-domain` and confirm nothing is posted (quickstart.md, manual scenario 1).

### Implementation for User Story 1

- [X] T014 [P] [US1] Add email fixtures to `zerver/tests/fixtures/email/` for: a plain message from a development user, two `From` headers, two mailboxes in one `From`, an injected `Authentication-Results` header, a DKIM-signed message for an aligned domain, and one signed for another domain
- [X] T015 [US1] Implement `zerver/lib/email_in/sender_verification.py`: one function wrapping the library chosen in T001 that returns the frozen dataclass of data-model.md "Non-persisted values" (`verified_from_domain`, `method`), applying the three conditions of the inbound-mail contract "Sender verification" (R1), ignoring every verification header inside the message, and returning unverified on any error or timeout (FR-008, FR-009)
- [X] T016 [US1] Add sender verification tests to `zerver/tests/test_email_in.py` with DNS mocked: aligned DKIM pass, aligned SPF pass, SPF pass for an unaligned domain, DKIM for another domain, DMARC fail, no records, DNS timeout, zero or multiple `From` headers or mailboxes, and injected `Authentication-Results` ignored
- [X] T017 [US1] Integrate verification at `DATA` time in `zerver/lib/email_mirror_server.py`: run it once per message in a thread with a bounded total timeout, reply `550 5.7.1 Sender authentication failed` and queue nothing when every accepted recipient needs a verified sender and there is none, and add optional `mail_from`, `peer`, and `verified_from_domain` to each queue event per the inbound-mail contract "Queue event"; commit with T001, T015, T016 (plan commit 5)
- [X] T018 [US1] Pass the new event fields from `MirrorWorker` in `zerver/worker/email_mirror.py` through `process_message` in `zerver/lib/email_mirror.py` to `zerver/lib/email_in/process.py`, treating an event without `verified_from_domain` (older events, IMAP polling) as unverified; add SMTP reply and event-shape tests to `zerver/tests/test_email_mirror.py`
- [X] T019 [P] [US1] Implement `zerver/lib/email_in/sender.py`: parse the single `From` mailbox (FR-012) and `get_email_in_sender(realm, addr_spec)` with exactly the filter of R8 (`delivery_email` case-insensitive, active, not a bot, not a mirror dummy, realm not deactivated, exactly one match)
- [X] T020 [P] [US1] Add the `InboundEmailLog` model in `zerver/models/inbound_email_logs.py` with its migration in `zerver/migrations/` and the `(realm, timestamp)` index, defining fields exactly as data-model.md `InboundEmailLog.realm`, `InboundEmailLog.timestamp`, `InboundEmailLog.sender_address`, `InboundEmailLog.sender_verified`, `InboundEmailLog.resolved_user`, `InboundEmailLog.channel`, `InboundEmailLog.address_kind`, `InboundEmailLog.outcome`, `InboundEmailLog.reason`, `InboundEmailLog.notice_sent`, and `InboundEmailLog.dedup_key`; export the model from `zerver/models/__init__.py` and mark the table as not exported in `zerver/lib/export.py` (R16)
- [X] T021 [US1] Implement the channel-address path in `zerver/lib/email_in/process.py`, evaluating the steps of the inbound-mail contract "Worker outcomes" for rule 3 in the listed order: re-check the token, require `verified_from_domain` to equal the parsed `From` domain, resolve the user with `get_email_in_sender` using the realm of the address row, require `ChannelInboundEmailAddress.enabled` (data-model.md), pre-check with `access_stream_for_send_message`, require a non-empty body, then post the text body with `check_send_message` as the user with client `ZulipEmailIn` and the topic from the T003 helper (R9, FR-014 to FR-016); one `InboundEmailLog` row per destination for every outcome (depends on T012, T018, T019, T020)
- [X] T022 [US1] Add duplicate suppression to `zerver/lib/email_in/process.py`: compute the key of R15 into data-model.md `InboundEmailLog.dedup_key`, and record outcome `DUPLICATE` without posting when the same key exists within 7 days
- [X] T023 [P] [US1] Add development-only `--rcpt-to` and `--verified-from-domain` options to `zerver/management/commands/send_to_email_mirror.py` (quickstart.md), refusing to run outside the development environment
- [X] T024 [US1] Add the forged-sender suite to `zerver/tests/test_email_in.py` (SC-004): no verification, `verified_from_domain` different from the `From` domain, two `From` headers, injected `Authentication-Results`, event without the new keys; each asserts no message, no outgoing email, and an `InboundEmailLog` row with the unverified reason
- [X] T025 [US1] Add the permission matrix to `zerver/tests/test_email_in.py` (SC-005): public channel, private channel unsubscribed, restricted posting group, guest, archived channel, disabled email-in, deactivated user, bot address, mirror-dummy address, alias address, and the same address existing in two organizations (only the destination's organization is searched)
- [X] T026 [US1] Add posting tests to `zerver/tests/test_email_in.py`: attribution and topic from subject, empty subject uses the mirror's default topic, over-long subject and channels without named topics follow the T003 helper, empty body posts nothing, one email to two inbound addresses is evaluated per destination, redelivery posts once, wildcard-mention and length limits apply as in the app, and no token or body appears in captured logs or `InboundEmailLog` rows (commit T019 to T026 together as plan commit 6)

**Checkpoint**: User Story 1 is functional and testable through the worker without any UI.

---

## Phase 4: User Story 2 - See, share, and control a channel's inbound address (Priority: P1)

**Goal**: A channel administrator turns email-in on or off in channel settings, sees and copies the address, and can regenerate it. Nobody without access and posting permission can see the address.

**Independent Test**: As a channel administrator, enable email-in in channel settings, copy the displayed address, confirm mail to it is accepted at `RCPT`; disable it and confirm nothing is posted; regenerate and confirm the old address is rejected like a nonexistent one.

### Implementation for User Story 2

- [X] T027 [US2] Add `GET` and `PATCH /json/streams/{stream_id}/email_in` and `POST /json/streams/{stream_id}/email_in/regenerate` in `zerver/views/streams.py` with routes in `zproject/urls.py`, exactly as the REST contract: access checks of R7 reusing `access_stream_by_id`, `access_stream_for_send_message`, and `can_administer_accessible_channel`; `email` key present only when enabled and the user may post (FR-006); `400` with the contract's message when the feature is off; all state changes through the T008 actions
- [X] T028 [US2] Document the three endpoints in `zerver/openapi/zulip.yaml` with a `tools/create-api-changelog` entry under `api_docs/unmerged.d/`, and add examples in `zerver/openapi/python_examples.py` or curl examples as neighboring channel endpoints do
- [X] T029 [US2] Add endpoint tests to `zerver/tests/test_email_in.py`: each viewer role of R7 (administrator who can post, administrator with metadata-only access, poster who is not an administrator, non-poster, user without access to a private channel), identical error for invalid and inaccessible channel ids, idempotent `PATCH`, regenerate before first enable, archived channel, feature switch off, audit rows, and old address rejected after regenerate (commit with T027, T028)
- [X] T030 [P] [US2] Add a "Post by email" partial in `web/templates/stream_settings/` and include it in the General tab from `web/templates/stream_settings/stream_settings.hbs`, rendered only when `server_email_in_enabled` is true, with translated strings and the address rendered as text (web UI contract, "Channel settings")
- [X] T031 [US2] Wire the section in `web/src/stream_edit.ts`: load state from `GET /json/streams/{id}/email_in` when the panel opens, show controls per the viewer table of the web UI contract, toggle through `PATCH`, copy with the existing `ClipboardJS` pattern, and regenerate through a confirmation dialog stating that the old address stops working; leave the legacy "Generate email address" action unchanged
- [X] T032 [P] [US2] Style the section in `web/styles/subscriptions.css` following `.claude/rules/css.md`, so a long address wraps or scrolls and never overflows at narrow widths
- [X] T033 [US2] Add node tests for the section in `web/tests/stream_edit.test.cjs`: hidden when the server switch is off, each viewer role, toggle, copy, and regenerate flows
- [X] T034 [P] [US2] Update `starlight_help/src/content/docs/message-a-channel-by-email.mdx` per `docs/documentation/helpcenter.md`: how to enable email-in, find and copy the address, who may post by email, the need to send from the account's own address, how sender verification affects delivery, and regenerating the address (FR-046)
- [X] T035 [US2] Verify the section with the `visual-test` skill against `.claude/rules/ui-testing.md` and the web UI contract: light and dark themes, narrow widths, keyboard focus order, a long-string locale, and the three viewer roles, fixing anything found in `web/templates/stream_settings/` and `web/styles/subscriptions.css` (commit T030 to T035 together as plan commit 7) — Implementation note: checked with a Puppeteer run as an organization owner (light, dark, 480px width, regenerate dialog); the other viewer roles, keyboard order and long strings were checked through the template conditions and node tests, not in a browser.

**Checkpoint**: User Stories 1 and 2 together deliver the P1 scope end to end.

---

## Phase 5: User Story 3 - Reply by email to a channel message (Priority: P2)

**Goal**: Replying to a channel notification email posts as the notified user into the message's current channel and topic, through an opaque, expiring `reply+<token>` address.

**Independent Test**: Trigger a notification email for a channel message, confirm `Reply-To` is `reply+<32 hex>@…`, send a fixture to it, and confirm the reply appears in the message's channel and topic as the notified user; repeat after moving the message, after expiry, and after deactivating the user (quickstart.md, manual scenario 2).

### Implementation for User Story 3

- [X] T036 [US3] Add `EMAIL_IN_REPLY_TOKEN_VALIDITY_DAYS` per data-model.md "Settings" to `zproject/default_settings.py`
- [X] T037 [US3] Change `create_missed_message_address` in `zerver/lib/email_mirror.py` and `MissedMessageEmailAddress.__str__` in `zerver/models/scheduled_jobs.py` so that, when the feature is enabled and the message is a channel message, the stored token and rendered address take the second shape defined in data-model.md "Changed model: `MissedMessageEmailAddress`" (`MissedMessageEmailAddress.email_token`); direct messages and the switch-off case keep the `mm` shape (FR-018, FR-019, FR-023, R10)
- [X] T038 [US3] Add reply-address parsing and lookup to `zerver/lib/email_in/addresses.py` and its `RCPT` handling in `zerver/lib/email_mirror.py` and `zerver/lib/email_mirror_server.py`: accept only an exact 32-hex token whose row exists, is within the validity defined in data-model.md "Changed model: `MissedMessageEmailAddress`", belongs to a channel message, and has an active user; every failure gets the same constant reply as rule 3 and is never retried as rule 4 or 5 (inbound-mail contract, rule 2)
- [X] T039 [US3] Implement the reply path in `zerver/lib/email_in/process.py`: re-validate as in T038, drop auto-submitted mail, post through the existing `send_mm_reply_to_stream` so `check_send_message` runs as the stored user into the message's current channel and topic (FR-020, FR-021), keep the existing Notification Bot message on permission failure (R10), and write an `InboundEmailLog` row with `address_kind` `REPLY`
- [X] T040 [P] [US3] Delete a user's `MissedMessageEmailAddress` rows whose message is a channel message in `do_deactivate_user` in `zerver/actions/users.py` (FR-022), with a test in `zerver/tests/test_users.py` — Implementation note: legacy `mm` rows are kept on deactivation, as they are already refused for deactivated users and existing gateway behavior must not change.
- [X] T041 [P] [US3] Update `zerver/tests/test_message_notification_emails.py`: `Reply-To` is `reply+<32 hex>` for channel messages with the switch on, and unchanged for direct messages and with the switch off
- [X] T042 [US3] Add the reply suite to `zerver/tests/test_email_in.py`: reply lands in the current topic after the message is moved; expired, altered, never-issued, and 34-character `mm`-shaped tokens under `reply+` are rejected identically; a `reply+` token for a direct message is rejected; deactivated user; lost posting permission; reply to a deleted message; `From` of the reply not required to match; token never usable for another conversation or user; legacy `mm` addresses still work without expiry
- [X] T043 [P] [US3] Update `starlight_help/src/content/docs/using-zulip-via-email.mdx`: replying to channel notifications by email, the validity period, and that the reply address should not be forwarded (commit T036 to T043 together as plan commit 8)

**Checkpoint**: Reply by email works independently of US4 to US6.

---

## Phase 6: User Story 4 - Attachments and images come through (Priority: P2)

**Goal**: HTML bodies become readable Zulip Markdown, attachments and inline images are uploaded as the sender within limits, and remote images become ordinary links. The server makes no request because of email content.

**Independent Test**: Send a multipart fixture with an HTML body, a PDF, an inline `cid:` image, and a remote `https` image; confirm formatted text, a working file link, the inline image displayed, the remote image as a previewed link, and no outbound request by the worker (quickstart.md, manual scenario 3).

### Implementation for User Story 4

- [X] T044 [P] [US4] Add `EMAIL_IN_MAX_REMOTE_IMAGES` per data-model.md "Settings" to `zproject/default_settings.py`
- [X] T045 [P] [US4] Add multipart fixtures to `zerver/tests/fixtures/email/`: plain and HTML alternatives with lists, links, and emphasis; HTML with script, style, form, and tracking-pixel content; a PDF attachment; an inline `cid:` image, referenced and unreferenced; remote images with `https`, `http`, loopback, link-local, metadata-address, `file:`, and `data:` sources; more remote images than the cap
- [X] T046 [US4] Add a converter subclass hook to `zerver/lib/markdown/from_html.py` that receives a `cid`-to-URL map and a remote image cap, without changing the output of the existing `convert_html_to_markdown` callers; cover it in the existing tests for that module
- [X] T047 [US4] Implement body composition in `zerver/lib/email_in/content.py` per R11 steps 1 and 4 and R12: prefer the converted HTML part, fall back to plain text, keep quote stripping and footer filtering as in the legacy path, keep only `http` and `https` image links up to `EMAIL_IN_MAX_REMOTE_IMAGES`, and contain no code that issues a network request (FR-024, FR-027 to FR-029)
- [X] T048 [US4] Implement attachment and inline-image handling in `zerver/lib/email_in/content.py` per R11 steps 2 and 3: for each part with a filename or `Content-ID`, check `realm.get_max_file_upload_size_mebibytes()` and `check_upload_within_quota` before `upload_message_attachment` as the sender; replace `cid:` references with links to the uploaded part; append unreferenced inline parts as attachment links; refuse the whole post, naming the file, when any part is refused (FR-025, FR-026, US4 scenario 6)
- [X] T049 [US4] Call `zerver/lib/email_in/content.py` from the channel path and reply path in `zerver/lib/email_in/process.py`, after the permission pre-check and duplicate check and before `check_send_message`, recording the too-large and quota reasons in `InboundEmailLog.reason` (data-model.md)
- [X] T050 [US4] Add content tests to `zerver/tests/test_email_in.py` (SC-008, US4): HTML structure preserved and active content discarded; attachment owned by the sender, claimed by the message, and readable by exactly the message's audience; inline image displayed like an uploaded image; oversize attachment and exhausted quota post nothing; nothing is uploaded for unverified or unpermitted mail
- [X] T051 [US4] Add the remote-image suite to `zerver/tests/test_email_in.py` (SC-006): for each non-public, non-web, and redirecting source in the T045 fixtures, assert with `responses` and no registered URLs that no request is attempted, that the message is still posted, and that the image cap is applied (commit T044 to T051 together as plan commit 9)

**Checkpoint**: Email content fidelity is complete for channel posts and replies.

---

## Phase 7: User Story 5 - Know when an email was not delivered (Priority: P3)

**Goal**: A verified sender whose email could not be posted gets one short notice with a reason and an excerpt. Unverified, automatic, or looping mail gets none, and no notice reveals a channel the sender cannot access.

**Independent Test**: Send a verified email from a user to a channel they cannot post in and confirm one notice at `/emails` with generic wording and no channel name; send unverified mail with a forged sender and confirm no outgoing email (quickstart.md, manual scenario 4, step 1).

### Prerequisite limits for User Story 5 (plan commit 10)

- [X] T052 [US5] Add `EMAIL_IN_MAX_MESSAGE_SIZE_MIB` to `zproject/default_settings.py`, and `RATE_LIMITING_EMAIL_IN_USER_RULES` and `RATE_LIMITING_EMAIL_IN_CHANNEL_RULES` to `zproject/computed_settings.py` next to `RATE_LIMITING_MIRROR_REALM_RULES`, per data-model.md "Settings"
- [X] T053 [US5] Implement per-user and per-channel `RateLimitedObject` subclasses in `zerver/lib/email_in/rate_limits.py`, modeled on `RateLimitedRealmMirror`
- [X] T054 [US5] Apply limits at the gateway in `zerver/lib/email_mirror_server.py` and `zerver/lib/email_mirror.py`: the existing `rate_limit_mirror_by_realm` plus the per-channel limiter for rule 3 addresses with a correct token, replying `451 4.7.1 Rate limited`; pass `EMAIL_IN_MAX_MESSAGE_SIZE_MIB` to `aiosmtpd` as `data_size_limit` so oversize mail gets `552` before queueing (R15, FR-041, FR-042)
- [X] T055 [US5] Apply the per-user limiter in `zerver/lib/email_in/process.py` at the step given in the inbound-mail contract "Worker outcomes" (after sender resolution, before any attachment handling), recording the rate-limited reason
- [X] T056 [US5] Add limit tests to `zerver/tests/test_email_in.py` and `zerver/tests/test_email_mirror.py`: per-channel and per-organization `451`, per-user refusal with nothing uploaded, `552` for oversize mail with nothing queued, and a wrong token never consuming or revealing a channel's limit

### Implementation for User Story 5

- [X] T057 [P] [US5] Add `RATE_LIMITING_EMAIL_IN_NOTICE_ADDRESS_RULES` and `RATE_LIMITING_EMAIL_IN_NOTICE_REALM_RULES` per data-model.md "Settings" to `zproject/computed_settings.py`, and the matching limiter classes to `zerver/lib/email_in/rate_limits.py` (FR-035)
- [X] T058 [P] [US5] Create `templates/zerver/emails/email_in_non_delivery.html`, `templates/zerver/emails/email_in_non_delivery.txt`, and `templates/zerver/emails/email_in_non_delivery.subject.txt`, with translated reason texts from a fixed set and a plain-text excerpt slot; no attachments, images, or original HTML (FR-032)
- [X] T059 [US5] Implement `zerver/lib/email_in/notices.py` with one decision function applying every condition of R13 and the inbound-mail contract "Non-delivery notice": verified sender only, non-empty envelope sender, not auto-submitted, list, or bulk mail, not from one of Zulip's own sending addresses, and within both notice rate limits; one generic text for unknown channel, wrong token, no matching account, and inaccessible channel; the channel name only when the resolved user passes `access_stream_by_id`; an excerpt of at most 500 characters of converted plain text; sent with `send_email` from the no-reply address with `Auto-Submitted: auto-replied` (FR-031 to FR-035)
- [X] T060 [US5] Call the decision function from every refusal branch in `zerver/lib/email_in/process.py` according to the "Notice to sender" column of the inbound-mail contract "Worker outcomes", set `InboundEmailLog.notice_sent` (data-model.md), and record a skipped notice when rate limited
- [X] T061 [US5] Add the notice suite to `zerver/tests/test_email_in.py` (SC-007): one notice with reason and excerpt for permission denied, disabled, malformed, rate limited, too-large attachment, and quota; none for unverified mail; identical generic text for unknown channel, wrong token, no account, and inaccessible channel; channel named only for a user with access; none for `Auto-Submitted`, `List-Id`, `Precedence: bulk`, `X-Auto-Response-Suppress`, empty envelope sender, or Zulip's own addresses; per-address and per-organization limits; no attachment or HTML in the notice
- [X] T062 [P] [US5] Add a section on non-delivery notices, including why some senders get none, to `starlight_help/src/content/docs/message-a-channel-by-email.mdx` (commit T057 to T062 together as plan commit 11)

**Checkpoint**: Failures are reported to verified senders and to nobody else.

---

## Phase 8: User Story 6 - Misaddressed mail is not silently lost (Priority: P3)

**Goal**: An organization administrator can designate a catch-all channel that receives mail sent to unmatched gateway addresses by verified members of the organization, clearly marked as misaddressed.

**Independent Test**: Configure a catch-all channel, send a verified email from a member to a nonexistent gateway address, and confirm it appears in the catch-all channel from the email gateway bot, marked as misaddressed; repeat unverified or from a non-member and confirm nothing is posted (quickstart.md, manual scenario 4, step 2).

### Implementation for User Story 6

- [X] T063 [US6] Add the realm field defined in data-model.md `Realm.email_in_catch_all_channel` to `zerver/models/realms.py` with its migration in `zerver/migrations/`, and export and remap it like `moderation_request_channel` in `zerver/lib/export.py` and `zerver/lib/import_realm.py`, with coverage in `zerver/tests/test_import_export.py`
- [X] T064 [US6] Add `do_set_realm_email_in_catch_all_channel` to `zerver/actions/realm_settings.py` (audit through the existing `REALM_PROPERTY_CHANGED` handling) and clear the setting when its channel is archived in `do_deactivate_stream` in `zerver/actions/streams.py`, following the rules of data-model.md `Realm.email_in_catch_all_channel`
- [X] T065 [US6] Accept `email_in_catch_all_channel_id` in `PATCH /json/realm` in `zerver/views/realm.py` and expose `realm_email_in_catch_all_channel_id` and the `realm`/`update` event in `zerver/lib/events.py`, `zerver/lib/event_schema.py`, and `zerver/lib/event_types.py`, per the REST contract; document both in `zerver/openapi/zulip.yaml` with a `tools/create-api-changelog` entry; follow every place `moderation_request_channel` appears (`git grep moderation_request_channel`)
- [X] T066 [US6] Add setting tests to `zerver/tests/test_realm.py`, `zerver/tests/test_events.py`, `zerver/tests/test_home.py`, `zerver/tests/test_audit_log.py`, and `zerver/tests/test_subs.py`: set, unset with `-1`, channel of another organization, inaccessible channel, non-administrator, event shape, and clearing on archive
- [X] T067 [US6] Implement `zerver/lib/email_in/catch_all.py` per R14: decide whether an unmatched destination is eligible (exactly one active organization on the server, catch-all set, never using a channel id from a malformed address); mask any token-shaped segment of the destination with `…`; build the post in the inbound-mail contract "Catch-all post format" (FR-037, FR-038)
- [X] T068 [US6] Apply rule 6 at the gateway in `zerver/lib/email_mirror.py` and `zerver/lib/email_mirror_server.py` per the inbound-mail contract `RCPT TO` and `DATA` tables: accept unmatched addresses only when a catch-all is active, treat a rule 3 failure as rule 6 in that case so wrong-token and nonexistent addresses stay identical, never treat a disabled channel or an invalid or expired reply address as rule 6 (FR-039), and require a verified sender at `DATA`
- [X] T069 [US6] Implement the unmatched path in `zerver/lib/email_in/process.py`: post to the catch-all channel as the email gateway bot in topic "Misaddressed email" only when the sender is verified and resolves through `get_email_in_sender` to a user of that organization; otherwise refuse; write an `InboundEmailLog` row with `address_kind` `UNMATCHED` and outcome `ROUTED_TO_CATCH_ALL` or `REFUSED` (data-model.md `InboundEmailLog.address_kind`, `InboundEmailLog.outcome`)
- [X] T070 [US6] Add catch-all routing tests to `zerver/tests/test_email_in.py`: verified member routed with sender and masked destination shown; unverified sender, non-member, bot, no catch-all set, and a server with two organizations post nothing; wrong token and unknown channel id behave identically with a catch-all active; disabled channel and expired reply address never routed; a near-miss token is masked in the post and in logs
- [X] T071 [US6] Add the "Channel for misaddressed email" dropdown and the FR-040 warning text from the web UI contract to `web/templates/settings/organization_settings_admin.hbs`, wired like the `moderation_request_channel` picker in `web/src/settings_org.ts`, `web/src/settings_components.ts`, `web/src/admin.ts`, `web/src/state_data.ts`, and `web/src/server_events_dispatch.js`; shown only when `server_email_in_enabled` is true; include the setting in the channel-archive warning in `web/src/stream_edit.ts` and `web/templates/confirm_dialog/confirm_deactivate_stream.hbs`
- [X] T072 [US6] Add node tests in `web/tests/settings_org.test.cjs` and `web/tests/dispatch.test.cjs`, with the event fixture in `web/tests/lib/events.cjs` — Implementation note: covered in `web/tests/dispatch.test.cjs` and `web/tests/dispatch_subs.test.cjs`; `web/tests/settings_org.test.cjs` has no tests for the sibling channel dropdowns to extend.
- [X] T073 [P] [US6] Add a catch-all section to `starlight_help/src/content/docs/message-a-channel-by-email.mdx`, linked from the setting, covering how to configure it, who can trigger it, and the advice to restrict the channel's audience (FR-046)
- [X] T074 [US6] Verify the organization setting with the `visual-test` skill against `.claude/rules/ui-testing.md`: light and dark themes, narrow widths, non-administrator read-only view, and hidden when the server switch is off, fixing anything found in `web/templates/settings/organization_settings_admin.hbs` (commit T063 to T074 together as plan commit 12, with the backend setting and the web UI as separate commits if that reads better in review) — Implementation note: checked with a Puppeteer run as an organization owner (light, dark, 480px width); the read-only and switch-off states were checked through the template conditions, not in a browser.

**Checkpoint**: All six user stories are functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Audit access, retention, the optional relay mode, operator documentation, and final verification.

- [X] T075 Add `GET /json/realm/inbound_email_log` in `zerver/views/realm.py` with its route in `zproject/urls.py`, exactly as the REST contract (organization administrators only, only the caller's organization's rows, no channel names), documented in `zerver/openapi/zulip.yaml` with a `tools/create-api-changelog` entry, and tested in `zerver/tests/test_email_in.py` including that another organization's rows and rows with no organization are never returned (FR-044)
- [X] T076 Add `EMAIL_IN_LOG_RETENTION_DAYS` per data-model.md "Settings" to `zproject/default_settings.py`; create `zerver/management/commands/purge_email_in_data.py` that deletes `InboundEmailLog` rows older than that setting and expired second-shape `MissedMessageEmailAddress` rows (data-model.md "Changed model: `MissedMessageEmailAddress`"), never touching `mm` rows; schedule it daily in `puppet/zulip/manifests/app_frontend_once.pp`; test it in `zerver/tests/test_management_commands.py` (commit with T075 as plan commit 13)
- [X] T077 Add the trusted authserv-id mode of R3 to `zerver/lib/email_in/sender_verification.py`, with `EMAIL_IN_TRUSTED_AUTHSERV_ID` per data-model.md "Settings" in `zproject/default_settings.py` and `zproject/prod_settings_template.py`, and tests in `zerver/tests/test_email_in.py` (topmost matching header only, other authserv-ids ignored, `dmarc=pass` with matching `header.from` required, unset means all such headers are ignored). Keep it as one commit that can be dropped without affecting any other task
- [X] T078 [P] Update `docs/production/email-gateway.md`: `EMAIL_IN_ENABLED`, the mail-server prerequisites for sender verification, deployments that get no attribution (IMAP polling, relays) and `EMAIL_IN_TRUSTED_AUTHSERV_ID` with the RFC 8601 header-stripping requirement, rate limit and size settings, log retention, rollback by turning the switch off, and the residual risks listed in research.md (FR-046; plan commit 14)
- [X] T079 [P] Confirm in `zerver/lib/export.py` and `zerver/tests/test_import_export.py` that `ChannelInboundEmailAddress` and `InboundEmailLog` are absent from organization exports and that an imported organization has email-in disabled on every channel
- [X] T080 Run the automated and manual scenarios of `specs/001-email-in-channel-posting/quickstart.md` in the development environment, including the optional SMTP-level `swaks` check that a wrong token and an unknown channel id return the same line, and fix anything that differs — Implementation note: the automated validation was run and passes. The manual scenarios and the `swaks` check were not run against a development server; their steps are exercised by `zerver/tests/test_email_in.py` (including a real SMTP conversation) and `TestSendToEmailMirror`.
- [X] T081 Run `./tools/lint`, `./tools/test-backend zerver.tests.test_email_in zerver.tests.test_email_mirror zerver.tests.test_message_notification_emails zerver.tests.test_realm zerver.tests.test_events zerver.tests.test_openapi --coverage`, and `./tools/test-js-with-node`; close any coverage gap in `zerver/lib/email_in/` with the `fix-backend-coverage` skill — Implementation note: coverage of `zerver/lib/email_in/` is complete; coverage of the async handlers in `zerver/lib/email_mirror_server.py` could not be measured in this environment.
- [X] T082 Review the branch with the `self-review` skill and check the history against the commit sequence in `specs/001-email-in-channel-posting/plan.md`: each commit passes lint and tests alone, the T003 refactor and the T077 mode are separate commits, and no commit fixes an earlier one — Implementation note: the working tree was reviewed against the checklist; no commits were made, so the commit history checks do not apply.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **US1 (Phase 3)**: Depends on Foundational.
- **US2 (Phase 4)**: Depends on Foundational only. Independent of US1.
- **US3 (Phase 5)**: Depends on Foundational, and on T020 and T021 from US1 (`InboundEmailLog` and `zerver/lib/email_in/process.py`).
- **US4 (Phase 6)**: Depends on US1 (extends the channel path); extends the reply path too if US3 is present.
- **US5 (Phase 7)**: Depends on US1. Its too-large and quota notice cases need US4; without US4 those two cases are left out of T061.
- **US6 (Phase 8)**: Depends on US1 (verification, sender resolution, log). Uses the notice function from US5 if present.
- **Polish (Phase 9)**: T075 and T076 depend on US1 (and US3 for the reply-row purge); T077 depends on T015; T078 to T082 depend on all stories being delivered.

### User Story Dependencies

```text
Setup -> Foundational -+-> US2 (P1)
                       |
                       +-> US1 (P1) -+-> US3 (P2)
                                     +-> US4 (P2) -+
                                     +-------------+-> US5 (P3)
                                     +-> US6 (P3)
```

US1 and US2 are independent of each other and together form the P1 scope. Every later story builds on US1's worker path. No story depends on US2's UI, because tests and the development command enable email-in through the T008 action.

### Within Each User Story

- Settings and models before the modules that read them.
- `zerver/lib/email_in/` modules before their wiring in `process.py`, `email_mirror.py`, and `email_mirror_server.py`.
- Backend endpoints before the web UI that calls them.
- Tests are written with the code they cover and committed in the same commit.
- Tasks that edit the same file (`zerver/lib/email_in/process.py`, `zerver/tests/test_email_in.py`, `zerver/lib/email_mirror_server.py`, `zerver/openapi/zulip.yaml`) run in task-id order and are never marked [P] against each other.

### Parallel Opportunities

- Phase 1: T002 alongside T001.
- Phase 2: T007 alongside T006. T010 and T011 can proceed alongside T006 to T009 (different files) once T004 exists.
- US1 and US2 can be developed in parallel by different people after Phase 2.
- US1: T014, T019, T020, T023 are in separate files.
- US2: T030, T032, T034 are in separate files; the web work (T030 to T033) can start as soon as the REST contract is agreed, before T027 lands.
- US3: T040, T041, T043.
- US4: T044, T045.
- US5: T057, T058, T062.
- US6: T073.
- Polish: T078, T079.
- After US1, US3, US4, and US6 touch different modules apart from `process.py` and `test_email_in.py`, so they can be developed in parallel if merges into those two files are coordinated.

---

## Parallel Example: User Story 1

```bash
# Separate files, no dependency between them:
Task: "T014 Add email fixtures to zerver/tests/fixtures/email/"
Task: "T019 Implement zerver/lib/email_in/sender.py"
Task: "T020 Add the InboundEmailLog model in zerver/models/inbound_email_logs.py"
Task: "T023 Add --rcpt-to and --verified-from-domain to zerver/management/commands/send_to_email_mirror.py"
```

## Parallel Example: User Story 2

```bash
Task: "T030 Add the Post by email partial in web/templates/stream_settings/"
Task: "T032 Style the section in web/styles/subscriptions.css"
Task: "T034 Update starlight_help/src/content/docs/message-a-channel-by-email.mdx"
```

## Parallel Example: User Story 3

```bash
Task: "T040 Delete reply rows on deactivation in zerver/actions/users.py"
Task: "T041 Update zerver/tests/test_message_notification_emails.py"
Task: "T043 Update starlight_help/src/content/docs/using-zulip-via-email.mdx"
```

## Parallel Example: User Story 4

```bash
Task: "T044 Add EMAIL_IN_MAX_REMOTE_IMAGES to zproject/default_settings.py"
Task: "T045 Add multipart fixtures to zerver/tests/fixtures/email/"
```

## Parallel Example: User Story 5

```bash
Task: "T057 Add notice rate limit rules in zproject/computed_settings.py and zerver/lib/email_in/rate_limits.py"
Task: "T058 Create templates/zerver/emails/email_in_non_delivery.*"
Task: "T062 Add the non-delivery section to starlight_help/src/content/docs/message-a-channel-by-email.mdx"
```

## Parallel Example: User Story 6

```bash
# After T065:
Task: "T067 Implement zerver/lib/email_in/catch_all.py"
Task: "T071 Add the dropdown to web/templates/settings/organization_settings_admin.hbs"
Task: "T073 Add the catch-all section to the help center"
```

---

## Implementation Strategy

### Before starting

The plan flags three "pause and discuss" conditions (security-sensitive code, migrations, unconfirmed design decisions) and lists ten decisions needing maintainer confirmation. They do not block these tasks, but a maintainer should read that list, and the seven decisions at the top of this file, before implementation is run. Everything stays unreachable until `EMAIL_IN_ENABLED` is set.

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational.
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: run the forged-sender suite and permission matrix, and quickstart.md manual scenario 1 using the action in place of the UI.

US1 alone proves the security-critical core (verified attribution with in-app permissions). It is not usable by administrators until US2 adds the settings UI, so the first release to design partners is US1 plus US2.

### Incremental Delivery

1. Setup + Foundational: switch, address entity, gateway recognition; nothing posts yet.
2. US1: verified posting as the sender (MVP, testable through the worker).
3. US2: endpoints and channel settings UI; P1 scope complete and demonstrable.
4. US3: reply by email.
5. US4: attachments and images.
6. US5: limits and non-delivery notices.
7. US6: catch-all channel.
8. Polish: audit endpoint, retention, relay mode, production docs, final verification.

Each step leaves the server deployable with the switch off or on.

### Parallel Team Strategy

1. Everyone completes Setup and Foundational together.
2. Developer A takes US1; Developer B takes US2 (backend endpoints, then web UI).
3. After US1: Developer A takes US3, Developer B takes US4, coordinating edits to `zerver/lib/email_in/process.py`.
4. US5, then US6, then Polish.

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task.
- [Story] labels map each task to its user story for traceability.
- Commit boundaries are noted as "plan commit N" on the last task of each group; task boundaries are finer than commit boundaries.
- Requirement coverage by phase: FR-001 to FR-005 and FR-017 in Phase 2; FR-008 to FR-016 and FR-043 in US1; FR-002, FR-006, FR-007 in US2; FR-018 to FR-023 in US3; FR-024 to FR-030 in US4; FR-031 to FR-035, FR-041, FR-042 in US5; FR-036 to FR-040 in US6; FR-044 to FR-046 in Phase 9 and the help center tasks of each story. FR-030 and FR-045 are met by absence (no fetcher, no raw-email store), as research R12 and R16 explain.
- SC-001 to SC-003, SC-009, and SC-010 are measured after release and have no implementation task beyond the `InboundEmailLog` data they are measured from.
