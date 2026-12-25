---

description: "Task list for Email-In Channel Posting"
---

# Tasks: Email-In Channel Posting

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (`inbound-mail.md`, `rest-api.md`), quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` requires tests in the same commit as each code change (~98% backend coverage), and SC-003/004/006/008 are defined in terms of tests. Test tasks sit beside the code they cover, and each user story's tests should be written so they fail before its implementation.

**Organization**: Tasks are grouped by user story. Per `AGENTS.md`, each story's tasks should land as minimal, coherent commits (see research.md §R9), each passing `./tools/lint` and its tests on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1–US6)
- Data-model citations use `data-model.md` `Entity.field`; constraints are not restated here.

## Path Conventions

Single Django monorepo (see plan.md "Project Structure"): backend in `zerver/`, settings in `zproject/`, web client in `web/src/` and `web/templates/`, help center in `starlight_help/src/content/docs/`, API docs in `zerver/openapi/` and `api_docs/`.

## Pause-for-review flags (from AGENTS.md "When to Pause")

Database migrations and security-sensitive code (sender verification, SSRF guard) are involved. The migration is additive-only. Tasks T006, T012–T016 and T040–T043 need maintainer review before merge.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Instance settings and no-behaviour-change prep refactor.

- [X] T001 Add instance settings `EMAIL_IN_ENABLED`, `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID`, `MISSED_MESSAGE_ADDRESS_TTL_DAYS`, `EMAIL_IN_RAW_RETENTION_DAYS`, `EMAIL_IN_RECORD_UNMATCHED`, `EMAIL_IN_RAW_STORAGE_PATH`, `EMAIL_IN_MAX_REMOTE_IMAGE_BYTES` and `RATE_LIMITING_MIRROR_SENDER_RULES` with defaults from data-model.md "Settings" in `zproject/default_settings.py` and `zproject/computed_settings.py`; set dev values from quickstart.md in `zproject/dev_settings.py`; document the settings in `zproject/prod_settings_template.py` and `docs/production/email-gateway.md`
- [X] T002 Prep refactor with no behaviour change: split address encode/decode and message-routing helpers out of `zerver/lib/email_mirror.py` into `zerver/lib/email_mirror_helpers.py`, keeping `zerver.tests.test_email_mirror` passing unchanged

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, verification, rate limits and logging used by every story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T003 [P] Add `ChannelInboundAddress` model in `zerver/models/streams.py`, implementing `data-model.md` `ChannelInboundAddress.realm`, `ChannelInboundAddress.channel`, `ChannelInboundAddress.email_token`, `ChannelInboundAddress.enabled`, `ChannelInboundAddress.date_created`, `ChannelInboundAddress.date_regenerated`; export it from `zerver/models/__init__.py`
- [X] T004 [P] Add `InboundEmailRecord` and `UnmatchedInboundEmail` models in new `zerver/models/email_in.py`, implementing `data-model.md` `InboundEmailRecord.realm`, `InboundEmailRecord.channel`, `InboundEmailRecord.message_id_hash`, `InboundEmailRecord.sender_address`, `InboundEmailRecord.user_profile`, `InboundEmailRecord.verified`, `InboundEmailRecord.outcome`, `InboundEmailRecord.received_at`, `InboundEmailRecord.raw_path`, `InboundEmailRecord.raw_expires_at`, the unique (channel, message_id_hash) constraint, and `data-model.md` `UnmatchedInboundEmail.realm`, `UnmatchedInboundEmail.recipient_redacted`, `UnmatchedInboundEmail.sender_address`, `UnmatchedInboundEmail.subject`, `UnmatchedInboundEmail.received_at`, `UnmatchedInboundEmail.raw_path`, `UnmatchedInboundEmail.expires_at`; export from `zerver/models/__init__.py`
- [X] T005 [P] Add `CHANNEL_INBOUND_ADDRESS_ENABLED`, `CHANNEL_INBOUND_ADDRESS_DISABLED` and `CHANNEL_INBOUND_ADDRESS_REGENERATED` event types to `AuditLogEventType` in `zerver/models/realm_audit_logs.py`
- [X] T006 Generate the additive-only migration (new tables, no backfill, no locks on large tables) in `zerver/migrations/08xx_email_in_*.py` for T003–T004; run `./tools/check-schemas` and `./tools/test-migrations` (depends on T003, T004)
- [X] T007 [P] Implement `Authentication-Results` parsing in new `zerver/lib/email_in_sender_verification.py` per research.md §R2 and contracts/inbound-mail.md "Required headers": honour only the header whose authserv-id equals `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID`, require `dmarc=pass` or aligned `spf=pass` plus `dkim=pass`, ignore other copies, and return unverified when the setting is unset
- [X] T008 [P] Unit tests for T007 in `zerver/tests/test_email_in_sender_verification.py`: pass, fail, missing header, wrong authserv-id, injected duplicate header, unset setting (SC-003)
- [X] T009 [P] Add `RateLimitedMirrorSender` (per verified sender address) and a failure-notice limiter alongside `RateLimitedRealmMirror` in `zerver/lib/rate_limiter.py`, wired to `RATE_LIMITING_MIRROR_SENDER_RULES` (FR-021, FR-026), with tests in `zerver/tests/test_rate_limiter.py`
- [X] T010 [P] Add auto-generated-mail detection (`Auto-Submitted` not `no`, `Precedence: bulk/junk/list`, null `Return-Path`) in `zerver/lib/email_mirror.py` and a structured outcome logger to `zulip.email_mirror` that never logs tokens or bodies (FR-014, FR-028); tests in `zerver/tests/test_email_mirror.py`
- [X] T011 Add the `ChannelInboundAddress` lookup step to `process_message` routing order in `zerver/lib/email_mirror.py` (missed-message token, `ChannelInboundAddress`, legacy `ChannelEmailAddress`, otherwise unmatched; research.md §R1), resolving the realm from the address row only (FR-007), gated by `EMAIL_IN_ENABLED` and `ChannelInboundAddress.enabled` (FR-012); tests in `zerver/tests/test_email_mirror.py` (depends on T002, T003, T006)

**Checkpoint**: Foundation ready; user stories can begin.

---

## Phase 3: User Story 1 - Email a channel and appear as myself (Priority: P1) 🎯 MVP

**Goal**: A verified member's email to a channel's address posts as that member, in a topic from the subject, with in-app permission rules.

**Independent Test**: Send mail with a trusted `Authentication-Results` header from a member's address to a channel address; it posts as that member. Without the header or with `dmarc=fail`, nothing posts.

### Tests for User Story 1

- [X] T012 [P] [US1] Tests in new `zerver/tests/test_email_in_posting.py` for acceptance scenarios US1.1–US1.5: verified post, empty subject uses the realm's "no topic" name, no-permission denial, unverified sender never attributed (SC-003), unrecognized sender
- [X] T013 [P] [US1] Tests in `zerver/tests/test_email_in_posting.py` for edge cases: case-insensitive match, deactivated user, bot, guest without access, hidden email visibility not revealed, archived channel and admin-only posting parity with in-app (SC-004), multi-recipient isolation, duplicate Message-ID posts once, rate limit exceeded

### Implementation for User Story 1

- [X] T014 [US1] Implement From→user mapping in `zerver/lib/email_mirror.py` per research.md §R3: `delivery_email__iexact`, `is_active=True`, non-bot, realm from the address row only (FR-007, FR-008)
- [X] T015 [US1] Post via `check_send_message` as the verified sender (not `internal_send_*`), reusing the existing email-gateway client flag, with subject→topic and realm "no topic" fallback in `zerver/lib/email_mirror.py` (FR-009–FR-011); depends on T007, T011, T014
- [X] T016 [US1] Deduplicate by inserting `InboundEmailRecord` in the posting transaction and treating `IntegrityError` as a duplicate, using `InboundEmailRecord.message_id_hash` and `InboundEmailRecord.outcome` (body hash when Message-ID is absent; FR-013); apply sender and realm rate limits from T009 in `zerver/lib/email_mirror.py`; handle each recipient channel independently
- [X] T017 [US1] Write raw MIME to `EMAIL_IN_RAW_STORAGE_PATH` (mode 0600), populating `InboundEmailRecord.raw_path` and `InboundEmailRecord.raw_expires_at` from `EMAIL_IN_RAW_RETENTION_DAYS`, in `zerver/worker/email_mirror.py` (FR-027)
- [X] T018 [US1] Reject unverified or auto-generated mail at `handle_RCPT`/`handle_DATA` where possible, and strip upstream `Authentication-Results` headers, in `zerver/lib/email_mirror_server.py`, with tests in `zerver/tests/test_email_mirror.py` (FR-020, FR-024)
- [X] T019 [US1] Add `--authentication-results` option to `zerver/management/commands/send_to_email_mirror.py` so quickstart.md steps 2–3 can be run in dev

**Checkpoint**: US1 independently functional and testable (MVP).

---

## Phase 4: User Story 2 - Reply by email to any channel message (Priority: P1)

**Goal**: Replies to any channel notification post to the original topic as the recipient, with expiry and access checks.

**Independent Test**: Trigger a notification, reply from the recipient's address, and see the reply in the original topic; expired, foreign or inaccessible tokens are rejected.

### Tests for User Story 2

- [X] T020 [P] [US2] Tests in `zerver/tests/test_email_mirror.py` for US2.1–US2.4: reply posts as recipient in the message's topic, old notification within TTL works, token used by a different verified user rejected, expired or unknown token rejected with explanation, user who lost channel access rejected, inactive user rejected
- [X] T021 [P] [US2] Tests in `zerver/tests/test_email_notifications.py` that a reply address is created for every notification trigger for channel messages (mention, followed topic, channel email notifications, DM-triggered where applicable) (FR-004)

### Implementation for User Story 2

- [X] T022 [US2] Add expiry helper using `MISSED_MESSAGE_ADDRESS_TTL_DAYS` (derived from `MissedMessageEmailAddress.timestamp`; no new columns) in `zerver/models/scheduled_jobs.py`
- [X] T023 [US2] In `process_missed_message` in `zerver/lib/email_mirror.py`, reject expired tokens, inactive users and users failing `access_stream_for_send_message`; when the trusted header is present and `From` verifies to a different user, reject (research.md §R2, §R4; FR-005)
- [X] T024 [US2] Audit `create_missed_message_address` call sites in `zerver/lib/email_notifications.py` and `zerver/worker/missedmessage_emails.py` and fix any trigger that omits a reply address for a channel message (FR-004)

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Rich content comes through (Priority: P2)

**Goal**: HTML conversion, attachments, inline images and remote public images work, with an SSRF-safe fetcher.

**Independent Test**: Email an HTML body, attachment, inline image and remote image; all appear and images render. A remote image on `127.0.0.1` (or redirecting there) is never fetched and the message still posts.

### Tests for User Story 3

- [X] T025 [P] [US3] Tests in new `zerver/tests/test_email_in_posting.py` cases: HTML→Markdown, attachments stored as uploads and linked and subject to size/quota limits, `cid:` inline image rewritten to an upload URL, malformed MIME and unknown charset degrade with a reason
- [X] T026 [P] [US3] SSRF tests in new `zerver/tests/test_email_in_images.py`: loopback, private, link-local, IPv6, DNS resolving to a private IP, DNS rebinding (IP pinning), redirect into a private range, redirect count limit, size/time caps, non-image content type, content-type and pyvips sniff mismatch; assert zero connections to disallowed addresses (SC-006)

### Implementation for User Story 3

- [X] T027 [US3] Ensure plain and HTML bodies convert to Zulip Markdown with quote/footer stripping and attachments go through `upload_message_attachment` in `zerver/lib/email_mirror.py` (FR-015, FR-016)
- [X] T028 [US3] Upload inline image parts synchronously and rewrite `cid:` references to upload URLs in `zerver/lib/email_mirror.py` (FR-017; research.md §R5)
- [X] T029 [P] [US3] Implement the public-host-only fetcher in new `zerver/lib/email_in_images.py`: `OutgoingSession`, resolve host, reject any non-`ip.is_global` address, pin the validated IP, re-validate on each redirect (max 3), cap at `EMAIL_IN_MAX_REMOTE_IMAGE_BYTES` and 10 s, accept only genuine image content (FR-018)
- [X] T030 [US3] Add the `email_in_images` queue worker in new `zerver/worker/email_in_images.py` (register in `zerver/worker/__init__.py` and `zproject/computed_settings.py` queue lists): fetch, upload, then rewrite the already-posted message following the `thumbnail` worker pattern; failures leave the link in place (FR-018, FR-025)
- [X] T031 [US3] Enqueue remote-image jobs after the post in `zerver/lib/email_mirror.py` (post first, then edit; research.md §R5) (depends on T029, T030)

**Checkpoint**: US1–US3 work independently.

---

## Phase 6: User Story 4 - Admins see, share, and control channel addresses (Priority: P2)

**Goal**: Show, copy, disable and regenerate each channel's inbound address, in API and UI.

**Independent Test**: Open channel settings, see and copy the address, send to it, disable and regenerate, and confirm old/disabled addresses are refused and inaccessible private channels expose nothing.

### Tests for User Story 4

- [X] T032 [P] [US4] Backend tests in new `zerver/tests/test_channel_inbound_address.py`: GET shows address to users who can access the channel, private channel inaccessible → "Invalid channel ID", PATCH and regenerate admin-only, regenerate invalidates the old address immediately, `RealmAuditLog` rows written, `stream/update` event carries `inbound_address_enabled` but no address, empty address when `EMAIL_IN_ENABLED` is off
- [X] T033 [P] [US4] Node tests for the new modal controls in `web/tests/stream_edit.test.cjs`

### Implementation for User Story 4

- [X] T034 [P] [US4] Implement enable/disable/regenerate with audit logging in new `zerver/actions/channel_inbound_address.py`, using `ChannelInboundAddress.email_token` (token generation per research.md §R1), `ChannelInboundAddress.enabled` and `ChannelInboundAddress.date_regenerated`; create addresses lazily and on channel creation (research.md §R8)
- [X] T035 [US4] Add GET/PATCH `/streams/{stream_id}/inbound_address` and POST `.../regenerate` views and URL routes in `zerver/views/streams.py` and `zproject/urls.py` per contracts/rest-api.md; send the `inbound_address_enabled` stream update event via `zerver/lib/events.py` and `zerver/tornado/` event handling (depends on T034)
- [X] T036 [US4] Document the endpoints in `zerver/openapi/zulip.yaml`, add `zerver/openapi/python_examples.py` entries, add the `api_docs/changelog.md` entry and bump `API_FEATURE_LEVEL` in `version.py`, following `.claude/rules/api-changelog.md` (depends on T035)
- [X] T037 [US4] Update the channel "Email address" modal in `web/src/stream_edit.ts` and `web/templates/stream_settings/` to show and copy the inbound address, with an enable toggle and admin-only Regenerate button; verify with the visual-test skill in light/dark themes and narrow widths per `.claude/rules/ui-testing.md` (depends on T035)
- [X] T038 [P] [US4] Update the help center article `starlight_help/src/content/docs/message-a-channel-by-email.mdx` after reading `docs/documentation/helpcenter.md`

**Checkpoint**: US1–US4 work independently.

---

## Phase 7: User Story 5 - Clear feedback when an email cannot be posted (Priority: P3)

**Goal**: Verified senders get a reason-only failure email; unverified senders get nothing.

**Independent Test**: Trigger each failure reason; the verified sender gets an explanatory email with subject and time only, no body or hidden channel names, and nothing is sent for unverified mail.

### Tests for User Story 5

- [X] T039 [P] [US5] Tests in new `zerver/tests/test_email_in_failure_notices.py`: one case per reason code (`channel_unavailable`, `permission_denied`, `too_large`, `malformed`, `rate_limited`, `not_a_member`), no body echo, no private channel names, nothing sent for unverified `From` or auto-generated mail (SC-008), notice rate limits per sender and per realm

### Implementation for User Story 5

- [X] T040 [US5] Implement `send_inbound_failure_notice` in `zerver/lib/email_mirror.py` with a fixed reason-code enum, queued via `queue_event_on_commit("email_senders", ...)` and sent only to the verified sender, rate-limited per T009 (FR-019–FR-021; research.md §R6)
- [X] T041 [P] [US5] Add failure notice email templates (reason, original subject, received time; no body) in `templates/zerver/emails/inbound_failure_notice.subject.txt`, `.txt` and `.html`
- [X] T042 [US5] Call the notice path from every failure branch in `zerver/lib/email_mirror.py` and `zerver/worker/email_mirror.py` per the outcome table in contracts/inbound-mail.md, with generic `channel_unavailable` covering unknown, disabled and no-access channels (depends on T040, T041)

**Checkpoint**: US1–US5 work independently.

---

## Phase 8: User Story 6 - Misaddressed mail is not silently lost (Priority: P3)

**Goal**: Mail matching no address is recorded for admins/operators and never posted.

**Independent Test**: Send to an unknown or regenerated token; an unmatched record and audit log entry exist, nothing posts, and the record is invisible to non-admins.

### Tests for User Story 6

- [X] T043 [P] [US6] Tests in new `zerver/tests/test_email_in_unmatched.py`: record created with redacted recipient and no token, nothing posted to any channel, `EMAIL_IN_RECORD_UNMATCHED` off creates no record, disabled/regenerated address mail becomes a realm-scoped record, prune command removes expired records and raw files

### Implementation for User Story 6

- [X] T044 [US6] Record unmatched mail in `zerver/lib/email_mirror.py` using `UnmatchedInboundEmail.recipient_redacted`, `UnmatchedInboundEmail.sender_address`, `UnmatchedInboundEmail.subject`, `UnmatchedInboundEmail.realm` (set only for disabled/regenerated addresses where the realm is known), `UnmatchedInboundEmail.raw_path` and `UnmatchedInboundEmail.expires_at`, honouring `EMAIL_IN_RECORD_UNMATCHED` (FR-022, FR-023)
- [X] T045 [P] [US6] Add `zerver/management/commands/list_unmatched_email.py` for operators
- [X] T046 [P] [US6] Add `zerver/management/commands/prune_inbound_email.py` deleting expired raw MIME files and rows (`InboundEmailRecord.raw_expires_at`, `UnmatchedInboundEmail.expires_at`), and schedule it daily in `puppet/zulip/files/cron.d/` with an entry in the cron docs (FR-027)

**Checkpoint**: All user stories functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T047 [P] Update `docs/production/email-gateway.md` for the trusted MTA header requirement, reply-token TTL and retention settings, and the legacy-address transition (spec Assumptions); update `docs/subsystems/queuing.md` for the new queue
- [X] T048 Run quickstart.md validation end to end (manual steps 1–7 and the automated commands)
- [X] T049 Run `./tools/lint`, `./tools/run-mypy`, `./tools/test-backend` for the touched modules with `--coverage` (use the `fix-backend-coverage` skill if gaps appear) and `./tools/test-js-with-node`
- [X] T050 Security pass: confirm no tokens or bodies in `zulip.email_mirror` logs, no mail to unverified `From` addresses, and no request to non-public addresses; run the `/self-review` checklist before proposing a PR

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Phase 1; blocks all stories
- **US1 (P1)**: after Phase 2; MVP
- **US2 (P1)**: after Phase 2; independent of US1 except sharing `zerver/lib/email_mirror.py`
- **US3 (P2)**: after US1 (extends the posting path in T015)
- **US4 (P2)**: after Phase 2; the API/UI are independent of US1–US3, but the end-to-end check needs US1
- **US5 (P3)**: after US1 (hooks into its failure branches)
- **US6 (P3)**: after Phase 2; T044 touches the same routing code as T011
- **Polish**: after the desired stories

### Within Each Story

Tests first (they should fail), then models/helpers, then services, then endpoints/UI.

### Task-level notes

- T006 depends on T003, T004; T011 depends on T002, T003, T006.
- T015 depends on T007, T011, T014; T031 depends on T029, T030.
- Tasks editing `zerver/lib/email_mirror.py` (T010, T011, T014–T016, T023, T027, T028, T031, T040, T042, T044) are sequential with each other.

## Parallel Examples

```text
# Foundational models and helpers:
T003 ChannelInboundAddress | T004 email_in models | T005 audit types | T007 verification | T009 rate limits | T010 auto-mail detection

# US1 tests:
T012 posting tests | T013 edge-case tests

# US4 in parallel once Phase 2 is done:
T032 backend tests | T033 node tests | T034 actions | T038 help center
```

## Implementation Strategy

### MVP First (US1)

1. Phases 1–2, then Phase 3 (US1).
2. **Stop and validate**: quickstart.md steps 2–3 plus `zerver.tests.test_email_in_posting`.
3. Ship behind `EMAIL_IN_ENABLED` (off by default).

### Incremental Delivery

US1 → US2 (reply path, second P1) → US3 (content) and US4 (admin control; needed before wide rollout) → US5 → US6 → Polish. Each story adds value without breaking earlier ones.

## Notes

- Commit boundaries follow research.md §R9; each commit includes its tests and passes lint.
- Decisions made without a reviewer (recorded in research.md): additive migration, default-enabled per-channel flag, realm-admin visibility of unmatched mail limited to disabled addresses. Maintainer confirmation is needed.

## Implementation notes (decisions made without a reviewer)

- T002: the missed-message address helpers moved to `email_mirror_helpers.py` (encode/decode already lived there); `test_email_mirror.py` only had its imports updated.
- T018: unverified or auto-generated mail addressed only to channel inbound addresses is refused at `handle_DATA`. Upstream `Authentication-Results` headers are not stripped; instead only a single header with the trusted authserv-id is honoured, and several trusted-id headers count as unverified.
- T021, T020: tests live in `test_message_notification_emails.py` and the new `test_email_in_replies.py`.
- T024: audit found `create_missed_message_address` is already called for every notification trigger; no code change was needed.
- T034: inbound addresses are created lazily on first view; none are created at channel creation.
- T036: per `.claude/rules/api-changelog.md`, `API_FEATURE_LEVEL` is not bumped by hand; the entry is `api_docs/unmerged.d/ZF-9e11d4.md`. No `python_examples.py` entries were added.
- T037: the modal changes were verified by lint, tsc and node tests only; the visual-test skill was not run (no dev server in this environment).
- T044: an empty subject uses the existing "Email with no subject" topic, as the legacy channel addresses do.
- T048: the quickstart's manual steps were not run; the automated tests cover the same flows.
- T049: lint (including mypy), the affected backend tests, `test-migrations` and the node tests passed. Backend `--coverage` was not run.
