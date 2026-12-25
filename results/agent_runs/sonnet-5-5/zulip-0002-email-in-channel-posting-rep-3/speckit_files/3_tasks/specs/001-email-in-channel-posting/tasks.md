---

description: "Task list for Email-In Channel Posting (Inbound Mail Gateway)"
---

# Tasks: Email-In Channel Posting (Inbound Mail Gateway)

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (inbound-email.md, rest-api.md, settings.md), quickstart.md

**Tests**: Included. The plan requires backend tests with every change (AGENTS.md, ~98% coverage) and lists the test modules in plan.md "Testing" and quickstart.md.

**Organization**: Tasks are grouped by user story. Paths are relative to the repository root. Per AGENTS.md, each task group below should land as minimal coherent commits that include their tests and pass `./tools/lint` (see research R12 for the suggested commit sequence).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1–US6) from spec.md
- Constrained `Stream` fields are cited as `data-model.md` `Stream.<field>`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server settings and test scaffolding used by every story

- [ ] T001 Add `EMAIL_GATEWAY_CHANNEL_POSTING_ENABLED`, `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID`, `MISSED_MESSAGE_ADDRESS_LIFETIME_DAYS`, `EMAIL_MIRROR_MAX_PARTS`, `EMAIL_MIRROR_REMOTE_IMAGE_MAX_BYTES` defaults in `zproject/default_settings.py` per `contracts/settings.md`
- [ ] T002 [P] Add `RATE_LIMITING_MIRROR_SENDER_RULES` and `RATE_LIMITING_BOUNCE_RULES` defaults in `zproject/default_settings.py` and document all new operator settings (commented) in `zproject/prod_settings_template.py`
- [ ] T003 [P] Enable `EMAIL_GATEWAY_CHANNEL_POSTING_ENABLED = True` and `EMAIL_GATEWAY_TRUSTED_AUTHSERV_ID` for the dev and test environments in `zproject/dev_settings.py` and `zproject/test_extra_settings.py` (per quickstart.md prerequisites)
- [ ] T004 [P] Add a test email fixture helper that can stamp an `Authentication-Results` header (authenticated / unauthenticated / wrong authserv-id variants) in `zerver/tests/test_email_mirror.py` (shared by later story tests)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, sender-authentication evidence, audit logging, dedupe and rate limiting that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Add `email_in_enabled`, `email_in_token`, `email_in_allow_external_senders` to `Stream` in `zerver/models/streams.py`, with types, defaults, uniqueness and token generation as defined in `data-model.md` `Stream.email_in_enabled`, `data-model.md` `Stream.email_in_token`, `data-model.md` `Stream.email_in_allow_external_senders`
- [ ] T006 Create the additive migration `zerver/migrations/08xx_stream_email_in.py` (use next free number): three `AddField`s, backfilling `data-model.md` `Stream.email_in_token` per row in batches via `RunPython` before making it non-null unique, following `docs/subsystems/schema-migrations.md`; run `./tools/test-migrations` / `./tools/check-schemas` as applicable
- [ ] T007 [P] Create `zerver/lib/email_mirror_auth.py` with `SenderAuthResult` and `get_sender_authentication(message)` per research R2 (RFC 8601 parsing, only topmost header with trusted authserv-id, `dmarc=pass` or aligned `dkim`/`spf` pass, unset setting ⇒ unauthenticated)
- [ ] T008 [P] Create `zerver/tests/test_email_mirror_authentication.py` covering pass/fail/missing header, wrong authserv-id, attacker header lower in message, misaligned domain, unset setting (FR-006)
- [ ] T009 [P] Add `log_email_mirror_event(...)` audit helper (outcome, sender, user_id, channel_id, reason, token truncated to 6 chars, no bodies) in `zerver/lib/email_mirror.py` per research R11 and `contracts/inbound-email.md`, with tests in `zerver/tests/test_email_mirror.py`
- [ ] T010 [P] Add `RateLimitedSenderMirror` in `zerver/lib/rate_limiter.py` and wire per-sender checks next to the existing `RateLimitedRealmMirror` use in `zerver/lib/email_mirror.py`; add tests in `zerver/tests/test_email_mirror.py` (FR-025)
- [ ] T011 [P] Add Redis dedupe helper (`SET NX EX 86400`, key `email_mirror_seen:<sha256(target, Message-ID)>`, fallback hash when Message-ID is missing) in `zerver/lib/email_mirror.py` and apply it in `zerver/worker/email_mirror.py`; add tests in `zerver/tests/test_email_mirror.py` and `zerver/tests/test_queue_worker.py` (FR-012)
- [ ] T012 [P] Add drop-automated-mail check (`Auto-Submitted` other than `no`, `Precedence: bulk|list|junk`, `List-Id`) in `zerver/lib/email_mirror.py` with tests in `zerver/tests/test_email_mirror.py` (FR-011)
- [ ] T013 Add address encode/decode for new-style channel addresses `<slug>.<32 hex>` and recipient classification per `contracts/inbound-email.md` in `zerver/lib/email_mirror_helpers.py`, with tests in `zerver/tests/test_email_mirror.py`

**Checkpoint**: Foundation ready — user story work can begin

---

## Phase 3: User Story 1 - Email a channel and appear as myself (Priority: P1) 🎯 MVP

**Goal**: An authenticated, permitted member emails a channel's address and the post appears as them.

**Independent Test**: Send an authenticated email from a member's mailbox to a channel with email-in enabled; verify the message is attributed to that member with the subject as topic; verify spoofed/unauthenticated, no-permission, disabled and empty-subject cases.

### Tests for User Story 1

- [ ] T014 [P] [US1] Create `zerver/tests/test_channel_email_in.py` with tests for acceptance scenarios 1–5 (authenticated post as member; announcement-only channel denied; `From` matches member but fails auth ⇒ not attributed; empty subject ⇒ "no topic"; email-in disabled ⇒ nothing posted) plus edge cases: deactivated user, bot, guest without access, archived channel, server setting off, `Re:`/`Fwd:` prefix stripping, duplicate To/Cc posts once

### Implementation for User Story 1

- [ ] T015 [US1] Resolve new-style addresses via exact match on `data-model.md` `Stream.email_in_token`, requiring `data-model.md` `Stream.email_in_enabled`, a non-archived channel and the server setting; otherwise generic reject, in `zerver/lib/email_mirror.py` (`validate_to_address`, routing) and `zerver/lib/email_mirror_server.py` (generic `550 5.1.1`, audit log via T009)
- [ ] T016 [US1] In `process_stream_message` in `zerver/lib/email_mirror.py`, attribute the post to the active non-bot user whose delivery email exactly matches `From` within `stream.realm` only when `get_sender_authentication` passes (FR-005/006/008), then call `access_stream_for_send_message` and `check_send_message` as that user (research R3)
- [ ] T017 [US1] Derive topic from subject with reply/forward prefixes stripped and the standard no-topic fallback, honoring `topics_policy`, in `zerver/lib/email_mirror.py` (FR-009)
- [ ] T018 [US1] Enforce `EMAIL_MIRROR_MAX_PARTS` MIME part-count and depth cap and body size limits in `zerver/lib/email_mirror.py` (edge case: enormous/nested MIME)
- [ ] T019 [US1] Run `./tools/test-backend zerver.tests.test_channel_email_in zerver.tests.test_email_mirror` and `./tools/lint` on changed files

**Checkpoint**: US1 is functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Reply by email to any channel message (Priority: P1)

**Goal**: Replying to a notification email posts as the recipient in the original topic, safely and within the address lifetime.

**Independent Test**: Trigger a notification, reply as the recipient (posts), as a different sender (rejected), after expiry (rejected), after deactivation (rejected), as auto-reply (dropped silently).

### Tests for User Story 2

- [ ] T020 [P] [US2] Add reply-address tests in `zerver/tests/test_email_mirror.py`: valid reply posts in same topic; older-than-`MISSED_MESSAGE_ADDRESS_LIFETIME_DAYS` rejected, within-lifetime old reply accepted; sender differing from `MissedMessageEmailAddress.user_profile` rejected; unauthenticated rejected; deactivated user or lost channel access ⇒ nothing posted; auto-submitted dropped with no bounce; error email has no message content
- [ ] T021 [P] [US2] Add test in `zerver/tests/test_users.py` (or the existing deactivation test module) that `do_deactivate_user` deletes the user's `MissedMessageEmailAddress` rows
- [ ] T022 [P] [US2] Add test for the expired-address cleanup management command in `zerver/tests/test_management_commands.py`

### Implementation for User Story 2

- [ ] T023 [US2] In `zerver/lib/email_mirror.py` (`validate_to_address`, `process_missed_message`) reject reply addresses whose `timestamp` is older than `settings.MISSED_MESSAGE_ADDRESS_LIFETIME_DAYS`, and require an authenticated sender whose address matches the `user_profile` delivery email (FR-004/010; research R4); add expiry helper in `zerver/models/scheduled_jobs.py`
- [ ] T024 [US2] Re-check user active status and channel/DM-recipient access at delivery for replies in `zerver/lib/email_mirror.py`, posting via `check_send_message` as the user
- [ ] T025 [P] [US2] Delete a user's `MissedMessageEmailAddress` rows in `do_deactivate_user` in `zerver/actions/users.py`
- [ ] T026 [P] [US2] Add management command `zerver/management/commands/delete_expired_missed_message_addresses.py` and register it in the cron configuration (`puppet/zulip/files/cron.d/` entry) per research R4
- [ ] T027 [US2] Run `./tools/test-backend zerver.tests.test_email_mirror` and `./tools/lint` on changed files

**Checkpoint**: US1 and US2 both work independently

---

## Phase 5: User Story 3 - Attachments and images come through (Priority: P2)

**Goal**: Converted body, attachments, inline images and safely fetched remote images appear like in-app content.

**Independent Test**: Email an HTML body with a PDF, an inline image and a public image URL; verify converted text, linked file, inline thumbnails, and that private/loopback/metadata/redirect-to-internal URLs are never contacted.

### Tests for User Story 3

- [ ] T028 [P] [US3] Add attachment/inline-image tests in `zerver/tests/test_channel_email_in.py` (HTML preferred over plain when richer; attachment linked with sender as owner and channel-audience access; `cid:` inline image thumbnail enqueued; oversize or over-quota part reported without failing whole message)
- [ ] T029 [P] [US3] Create `zerver/tests/test_email_mirror_images.py` testing `is_public_http_url` against `127.0.0.1`, `10.x`, `169.254.169.254`, IPv4-mapped IPv6, non-80/443 ports, hostnames resolving to private IPs, and redirect-to-internal (assert via mocked session that no request is made) (SC-006)
- [ ] T030 [P] [US3] Add `email_remote_images` worker tests in `zerver/tests/test_queue_worker.py` (success swaps link for uploaded image; non-image content type, oversize, timeout, >3 redirects leave the link; failure never raises)

### Implementation for User Story 3

- [ ] T031 [US3] Upload attachments and inline images via `upload_message_attachment` per part, catching `JsonableError` to collect rejected parts, in `zerver/lib/email_mirror.py` (FR-014/015; research R8); reference inline images as Markdown images
- [ ] T032 [P] [US3] Create `zerver/lib/email_mirror_images.py` with `is_public_http_url()` (scheme, port, all resolved A/AAAA must be globally routable, reject mapped/reserved ranges) and a bounded fetch helper using `OutgoingSession` with stream, 5s/10s timeouts, `EMAIL_MIRROR_REMOTE_IMAGE_MAX_BYTES` cap, ≤3 manually followed redirects each re-validated, `image/*` check; refuse to fetch if neither proxy nor guard applies (FR-016/017; research R9)
- [ ] T033 [US3] Create `zerver/worker/email_remote_images.py` consuming queue `email_remote_images` events `{message_id, realm_id, sender_id, url, attempt}`; upload as the sender and update the message body via `do_update_message`; register the queue in `zerver/lib/queue.py`/`zerver/worker/` registry and `puppet`/supervisor configs as other workers are (`git grep embed_links` for all registration points)
- [ ] T034 [US3] In `zerver/lib/email_mirror.py`, post remote image references as plain links and enqueue `email_remote_images` events without blocking posting (FR-018)
- [ ] T035 [US3] Run `./tools/test-backend zerver.tests.test_email_mirror_images zerver.tests.test_queue_worker zerver.tests.test_channel_email_in` and `./tools/lint`

**Checkpoint**: US3 works independently of US4–US6

---

## Phase 6: User Story 4 - Admins see, share, and control channel addresses (Priority: P2)

**Goal**: Channel settings show/copy the address, toggle email-in, and regenerate the address.

**Independent Test**: In channel settings confirm the address is shown and copyable to permitted viewers, disable ⇒ mail not posted, regenerate ⇒ old address rejected and new works; non-members of a private channel cannot see it.

### Tests for User Story 4

- [ ] T036 [P] [US4] Add API tests in `zerver/tests/test_channel_email_in.py` / `zerver/tests/test_streams.py`: `PATCH /streams/{id}` with `email_in_enabled` and `email_in_allow_external_senders` (admin only; `400` when server setting off), `POST /streams/{id}/email_address/regenerate` (403 without permission, 400 when not enabled, old token stops resolving), `GET email_address` returns new-style address, private channel non-member denied, stream events and `register` include the new booleans and never the token
- [ ] T037 [P] [US4] Add node tests for the settings UI logic in `web/tests/stream_edit.test.cjs` (or the existing stream settings test) covering address display, toggle and regenerate handlers

### Implementation for User Story 4

- [ ] T038 [US4] Add `do_change_stream_email_in_enabled`, `do_change_stream_email_in_allow_external_senders` and `do_regenerate_channel_email_in_token` (replace `data-model.md` `Stream.email_in_token`, send `stream op=update` events) in `zerver/actions/streams.py`
- [ ] T039 [US4] Extend `PATCH /streams/{id}` parameters `email_in_enabled`, `email_in_allow_external_senders` with `can_administer_channel_group` checks, add `POST /streams/{id}/email_address/regenerate` in `zerver/views/streams.py` and route in `zproject/urls.py`, and make `GET email_address` return the new-style address when enabled in `zerver/views/streams.py`
- [ ] T040 [P] [US4] Include `email_in_enabled` and `email_in_allow_external_senders` in stream dicts and `stream` events (`zerver/lib/streams.py`, `zerver/lib/events.py`, `zerver/lib/event_schema.py`, `zerver/tests/test_events.py`) and add `server_email_in_enabled` to the `register` response
- [ ] T041 [US4] Document in `zerver/openapi/zulip.yaml`: new PATCH parameters, regenerate endpoint, `stream` object fields, event and `register` changes; bump `API_FEATURE_LEVEL` in `version.py`; add the entry in `api_docs/changelog.md` per `.claude/rules/api-changelog.md`; run `./tools/test-backend zerver.tests.test_openapi`
- [ ] T042 [P] [US4] Add types and state for the new fields in `web/src/stream_data.ts` and `web/src/state_data.ts` (and the `stream_types` file), and handle `stream op=update` in `web/src/server_events_dispatch.js`/`stream_events.ts`
- [ ] T043 [US4] Extend the "Email address" section in `web/src/stream_edit.ts` and `web/templates/stream_settings/` with the address row and copy, "Allow posting by email" toggle, admin-only external-senders checkbox, and "Regenerate address" button with confirmation, hidden when `server_email_in_enabled` is false (research R10)
- [ ] T044 [US4] Run `./tools/test-js-with-node`, `./tools/lint`, and visually verify the settings UI per `.claude/rules/ui-testing.md` (`.claude/skills/visual-test/SKILL.md`): light/dark themes, narrow widths, long channel names, disabled states

**Checkpoint**: US1–US4 independently functional

---

## Phase 7: User Story 5 - Clear feedback when posting fails (Priority: P2)

**Goal**: Authenticated senders get a clear, safe, rate-limited error email; nobody else gets content or channel details.

**Independent Test**: Trigger each failure reason; confirm bounces only to authenticated matched senders, with truncated own text, no channel existence leaks, none for automated mail.

### Tests for User Story 5

- [ ] T045 [P] [US5] Create bounce tests in `zerver/tests/test_email_mirror_bounce.py`: permission-denied bounce to authenticated sender quoting ≤1000 chars of their own text; channel named only if visible to the sender; no bounce for unauthenticated/unknown sender, automated mail, or inaccessible channel (generic reason only); per-recipient rate limit; `Auto-Submitted: auto-replied` header; oversize-attachment bounce names the rejected part

### Implementation for User Story 5

- [ ] T046 [P] [US5] Create `zerver/lib/email_mirror_bounce.py` with `maybe_send_bounce(...)` and `RateLimitedBounceRecipient` per research R5 (uses `RATE_LIMITING_BOUNCE_RULES`)
- [ ] T047 [P] [US5] Add the error email templates (txt, html, subject) in `zerver/emails/` and register them as `send_email` templates (sent from `NOREPLY_EMAIL_ADDRESS`)
- [ ] T048 [US5] Call `maybe_send_bounce` from failure paths in `zerver/lib/email_mirror.py` (`process_message`, replacing the existing "notify sender of error" TODO) for permission denied, oversize/rejected attachment, malformed mail, and reply-address failures (no message content in the reply-failure case), and audit every outcome (FR-019–021, FR-027)
- [ ] T049 [US5] Ensure SMTP-time and worker rejections for unknown, disabled, archived, and inaccessible channels return the identical generic `550 5.1.1 Bad destination mailbox address` in `zerver/lib/email_mirror_server.py` and add a test in `zerver/tests/test_email_mirror.py` asserting responses are indistinguishable (US5.3)
- [ ] T050 [US5] Run `./tools/test-backend zerver.tests.test_email_mirror_bounce zerver.tests.test_email_mirror` and `./tools/lint`

**Checkpoint**: US5 independently verifiable

---

## Phase 8: User Story 6 - Non-members and unmatched mail handled safely (Priority: P3)

**Goal**: Opt-in external senders are posted under the gateway identity, labeled unverified; unmatched mail is rejected and audited.

**Independent Test**: With external senders enabled on one channel, mail from an unknown or unauthenticated address posts labeled as external; with it off nothing posts; mail to an unmatched address creates no post, gets a generic 550 and an audit line.

### Tests for User Story 6

- [ ] T051 [P] [US6] Add tests in `zerver/tests/test_channel_email_in.py` covering every row of the channel-address decision table in `contracts/inbound-email.md` for external senders (opt-in on/off, authenticated-unmatched, unauthenticated), the `**From (unverified external sender):**` body prefix, gateway-bot author, no attribution to any realm user
- [ ] T052 [P] [US6] Add tests in `zerver/tests/test_email_mirror.py` that mail matching no channel or reply address is never posted, returns generic 550 at SMTP time, and writes an audit log line (FR-022)

### Implementation for User Story 6

- [ ] T053 [US6] In `process_stream_message` in `zerver/lib/email_mirror.py`, when `data-model.md` `Stream.email_in_allow_external_senders` is true and the sender is unmatched or unauthenticated, post as the email gateway bot with the unverified-external prefix and never attribute to a realm user; otherwise reject with audit and no bounce (FR-023)
- [ ] T054 [US6] Ensure unmatched recipients are audited and rejected in `zerver/lib/email_mirror_server.py` and the IMAP/`send_to_email_mirror` worker path in `zerver/lib/email_mirror.py` through the shared `log_email_mirror_event`; confirm no catch-all `#email` routing exists
- [ ] T055 [US6] Run `./tools/test-backend zerver.tests.test_channel_email_in zerver.tests.test_email_mirror` and `./tools/lint`

**Checkpoint**: All user stories independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

- [ ] T056 [P] Update operator documentation in `docs/production/email-gateway.md` (trusted `Authentication-Results`, MTA must strip untrusted headers and stamp its own topmost, Smokescreen stays enabled, legacy addresses deprecated, raw-mail retention ≤7 days if debug capture is added) and `docs/production/system-configuration.md` for the new settings
- [ ] T057 [P] Add or update help center articles under `starlight_help/src/content/docs/` for channel email addresses and posting by email, after reading `docs/documentation/helpcenter.md` in full
- [ ] T058 [P] Add the new feature to `docs/subsystems/` email-gateway developer docs if present (`git grep -l email_mirror docs/`) and note the new worker in `docs/subsystems/queuing.md`
- [ ] T059 Include the new `Stream` fields in realm export/import and verify with `zerver/tests/test_import_export.py` (`zerver/lib/export.py`, `zerver/lib/import_realm.py`); ensure `email_in_token` is regenerated or handled safely on import
- [ ] T060 Security pass: confirm no logs contain bodies or full tokens (FR-027), no outbound request to private addresses (SC-006), and `From` is never trusted without authentication (SC-003); flag security-sensitive and migration changes for maintainer review per plan.md
- [ ] T061 Run quickstart.md manual scenarios 1–6 and the full automated check list (`./tools/test-backend` modules listed there, `./tools/test-js-with-node`, `./tools/lint`, `./tools/run-mypy`), then the `/self-review` checklist

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all stories
- **US1 (P1)** and **US2 (P1)**: start after Foundational; independent of each other (both touch `zerver/lib/email_mirror.py`, so sequence edits to that file)
- **US3 (P2)**: after Foundational; extends the US1 posting path (T031/T034 build on T016) but its worker and URL guard (T032, T033) are independent
- **US4 (P2)**: after Foundational (needs T005/T006); the UI/API do not depend on US1 posting code, though end-to-end verification of disable/regenerate uses US1
- **US5 (P2)**: after Foundational; hooks into failure paths of US1/US2 (T048 follows T016 and T023)
- **US6 (P3)**: after US1 (extends T016)
- **Polish (Phase 9)**: after the stories being shipped

### Within Each Story

Tests first (they should fail), then models/libs, then integration; commit per coherent idea.

### Suggested commit sequence (research R12)

1. US2 reply hardening (T012, T020–T026) — independently useful, separate PR
2. T007–T008 auth module
3. T005–T006, T038–T041 model, migration, actions, API docs
4. US1 + T009–T011, T013 routing/attribution
5. US5 bounce
6. US3 attachments, then remote image worker
7. US4 web UI, help center, operator docs

## Parallel Opportunities

- Setup: T002, T003, T004 together after T001
- Foundational: T007–T012 are in different files/areas and can run in parallel; T005→T006 sequential; T013 independent
- US2: T020–T022 tests together; T025 and T026 together
- US3: T028–T030 tests together; T032 in parallel with T031
- US4: T036–T037 tests together; T040 and T042 together
- US5: T046 and T047 together
- US6: T051 and T052 together
- Polish: T056–T058 together

### Parallel example: User Story 3

```text
Task: "Create zerver/tests/test_email_mirror_images.py ... (T029)"
Task: "Add email_remote_images worker tests ... (T030)"
Task: "Create zerver/lib/email_mirror_images.py ... (T032)"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 US1; validate with quickstart scenarios 2–3 (authenticated post; spoofed/unauthenticated not attributed)
3. Pair with US2 (also P1) before any rollout, since reply addresses currently let the token alone authorize posting

### Incremental Delivery

1. Foundation → US1 + US2 (core two-way email)
2. US4 (admin control) before enabling for design partners
3. US5 (feedback) and US3 (fidelity)
4. US6 (external senders, highest risk, last)
