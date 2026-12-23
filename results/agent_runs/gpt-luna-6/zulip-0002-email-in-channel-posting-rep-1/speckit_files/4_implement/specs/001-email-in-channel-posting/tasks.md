---
description: "Task list for Email-In Channel Posting"
---

# Tasks: Email-In Channel Posting

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: `plan.md`, `spec.md`; supporting decisions and contracts in `research.md`, `data-model.md`, `contracts/email-in-contract.md`, and `quickstart.md`.

**Tests**: Focused backend and frontend tests are included because the specification defines independent test criteria and the quickstart gives concrete validation scenarios.

**Organization**: Tasks are grouped by user story so each delivery increment can be implemented and validated independently after shared prerequisites.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish disabled-by-default server configuration for the pilot feature.

- [X] T001 Add disabled-by-default global email-in, gateway host, trusted MTA identity, pilot realm allowlist, and sender rate-limit defaults in `zproject/default_settings.py`; use the ownership, defaults, and behavior in `data-model.md` (Realm and channel settings).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add shared persistence and trusted ingress metadata required by all delivery stories.

**⚠️ CRITICAL**: Complete this phase before implementing user stories.

- [X] T002 Extend `ChannelEmailAddress` for one canonical route per channel while retaining legacy sender-specific routes, and add its migration in `zerver/models/streams.py` and `zerver/migrations/`; implement the field definitions in `data-model.md` (Channel email route: `ChannelEmailAddress.realm`, `ChannelEmailAddress.channel`, `ChannelEmailAddress.creator`, `ChannelEmailAddress.sender`, `ChannelEmailAddress.email_token`, `ChannelEmailAddress.date_created`, `ChannelEmailAddress.deactivated`), including the partial uniqueness and same-realm constraints.
- [X] T003 Add `InboundEmailDelivery` and `InboundEmailRawContent` models, export them from `zerver/models/__init__.py`, and add their migration in `zerver/models/email.py`, `zerver/models/__init__.py`, and `zerver/migrations/`; implement the field definitions in `data-model.md` (Inbound delivery: `InboundEmailDelivery.delivery_id`, `InboundEmailDelivery.realm`, `InboundEmailDelivery.sender_email`, `InboundEmailDelivery.user_profile`, `InboundEmailDelivery.channel`, `InboundEmailDelivery.outcome`, `InboundEmailDelivery.reason_code`, `InboundEmailDelivery.message`, `InboundEmailDelivery.is_catch_all`, `InboundEmailDelivery.received_at`, `InboundEmailDelivery.completed_at`; Retained raw email: `InboundEmailRawContent.delivery`, `InboundEmailRawContent.raw_message`, `InboundEmailRawContent.expires_at`).
- [X] T004 [P] Preserve trusted MTA authentication metadata and assign a stable internal delivery UUID before processing in `zerver/lib/email_mirror_server.py` and `zerver/management/commands/email_mirror.py`; strip or ignore sender-supplied authentication-result headers as specified in `contracts/email-in-contract.md`.
- [X] T005 Add shared feature-gate and trusted-sender resolution helpers for global enablement, pilot realm allowlisting, trusted `authserv-id`, aligned DMARC pass, and unique active verified account lookup in `zerver/lib/email_mirror_helpers.py`; follow `data-model.md` (Verified sender identity) and `contracts/email-in-contract.md` (Gateway addresses).

**Checkpoint**: Schema, rollout defaults, and trusted ingress context are ready for story work.

---

## Phase 3: User Story 1 - Post to a channel by email (Priority: P1) 🎯 MVP

**Goal**: An authenticated eligible account can create one channel message through that channel's inbound route, with ordinary channel permissions and the email subject as topic.

**Independent Test**: Submit an authenticated plain-text email to an enabled channel address and confirm one message appears in the intended channel as the matching account with the expected topic. Repeat with unknown, ambiguous, unverified, cross-realm, inactive, and unauthorized senders and confirm no message is created as another user.

### Tests for User Story 1

- [X] T006 [US1] Add gateway integration coverage for authenticated channel posting, sender rejection cases, private-channel ACLs, subject fallback, and current permission checks in `zerver/tests/test_email_mirror.py`.
- [X] T007 [US1] Add retry coverage proving the same trusted delivery UUID cannot create more than one message in `zerver/tests/test_email_mirror.py`.

### Implementation for User Story 1

- [X] T008 [US1] Implement canonical `channel+<channel_id>+<token>` address encoding and decoding while preserving legacy address decoding in `zerver/lib/email_mirror_helpers.py` and `zerver/lib/email_mirror.py`; use route field rules from `data-model.md` (Channel email route).
- [X] T009 [US1] Resolve canonical and legacy channel routes to their realm and channel, then apply global, realm, channel, route, account, visibility, and posting checks at delivery time in `zerver/lib/email_mirror.py`; use `data-model.md` (Verified sender identity) and the route rules in `contracts/email-in-contract.md`.
- [X] T010 [US1] Send accepted channel mail through `internal_send_stream_message` with the resolved user as sender, one extracted body, and the usable subject or empty topic; coordinate message creation with `InboundEmailDelivery.delivery_id` so retries are idempotent in `zerver/lib/email_mirror.py` and `zerver/actions/message_send.py`.
- [X] T011 [US1] Add a migration-safe route lookup path for existing sender-specific addresses that requires the authenticated sender to match the legacy route creator before posting in `zerver/lib/email_mirror.py`.

**Checkpoint**: A channel post can be accepted once as its authenticated sender, with current channel authorization enforced.

---

## Phase 4: User Story 2 - Reply to a channel message by email (Priority: P1)

**Goal**: A notification recipient can reply to its protected address and continue the original channel conversation, even for an old notification.

**Independent Test**: Reply to an old channel notification and confirm the message appears under the authenticated recipient in the original channel and topic. Try expired, invalid, sender-mismatched, inactive-account, and unauthorized replies and confirm no message is posted.

### Tests for User Story 2

- [X] T012 [US2] Add tests for notification reply-address generation, original channel/topic restoration, old notifications, sender-token mismatch, revoked references, and current posting permission in `zerver/tests/test_message_notification_emails.py` and `zerver/tests/test_email_mirror.py`.

### Implementation for User Story 2

- [X] T013 [US2] Generate gateway-host `reply+<reply_token>` addresses for channel notification emails using the existing `MissedMessageEmailAddress` reference in `zerver/lib/email_mirror.py` and `zerver/lib/email_notifications.py`; implement `data-model.md` (Notification reply reference: `MissedMessageEmailAddress.message`, `MissedMessageEmailAddress.user_profile`, `MissedMessageEmailAddress.email_token`, `MissedMessageEmailAddress.timestamp`, `MissedMessageEmailAddress.times_used`).
- [X] T014 [US2] Update inbound reply processing to require the authenticated sender to match the active referenced account's current verified address and to re-check current channel access before sending in `zerver/lib/email_mirror.py`.
- [X] T015 [US2] Preserve the original message's channel and topic for every valid reply regardless of reply subject or notification age, and record successful or failed reply delivery against the trusted delivery UUID in `zerver/lib/email_mirror.py`.

**Checkpoint**: Valid notification replies continue the original topic and reject mismatched or unauthorized senders.

---

## Phase 5: User Story 3 - Include email content and files (Priority: P2)

**Goal**: Accepted mail preserves readable text and formatting and exposes supported attachments and permitted images without fetching unapproved remote content.

**Independent Test**: Submit plain-text and HTML alternatives, supported attachments, inline images, approved-host images, unapproved-host images, malformed MIME, and oversized content. Confirm one readable body, accessible supported files, no fetch from unapproved hosts, and no partial message on rejection.

### Tests for User Story 3

- [X] T016 [US3] Add MIME and upload integration tests for alternative body selection, malformed content, supported attachment limits, inline images, and rejection without partial posting in `zerver/tests/test_email_mirror.py`.
- [X] T017 [US3] Add approved-host remote-image tests covering allowlist matching, unavailable hosts, redirects, private/loopback/link-local destinations, timeouts, and response-size limits in `zerver/tests/test_email_mirror.py`.

### Implementation for User Story 3

- [X] T018 [US3] Convert the selected plain-text or HTML alternative into one Zulip message body, preserving meaningful formatting and stripping quoted replies using the existing parsing utilities in `zerver/lib/email_mirror.py`.
- [X] T019 [US3] Upload supported attachments and inline images through existing Zulip upload helpers, applying existing upload size/content limits and rejecting unsupported or oversized content before message creation in `zerver/lib/email_mirror.py`.
- [X] T020 [US3] Fetch remote images only for exact administrator-approved hosts with bounded timeouts and sizes, and reject private, loopback, and link-local IPs while revalidating DNS and redirects in `zerver/lib/email_mirror_helpers.py` and `zerver/lib/email_mirror.py`.

**Checkpoint**: Supported content reaches Zulip once; invalid or unsafe content cannot create a partial post or trigger an unapproved fetch.

---

## Phase 6: User Story 4 - Manage channel addresses and catch-all delivery (Priority: P2)

**Goal**: Authorized channel managers and administrators can discover and control inbound addresses and configure permission-checked catch-all review routing and pilot availability.

**Independent Test**: View and copy public and private channel addresses as authorized and unauthorized users, toggle a channel route, test global/realm/channel disabled states, and route an unmatched address to a configured review channel. Confirm private route secrecy and ordinary posting ACLs remain enforced.

### Tests for User Story 4

- [X] T021 [P] [US4] Add API tests for canonical channel address discovery, private-channel visibility, disabled routes, legacy `sender_id` compatibility, and channel enablement authorization in `zerver/tests/test_streams.py`.
- [X] T022 [P] [US4] Add realm settings tests for feature enablement, pilot gating, catch-all channel realm/archive validation, remote-image host validation, and administrator-only updates in `zerver/tests/test_realm.py`.
- [X] T023 [P] [US4] Add catch-all gateway tests for configured and missing review channels, unmatched recipient handling, route identification, and ordinary review-channel permissions in `zerver/tests/test_email_mirror.py`.
- [X] T024 [P] [US4] Add frontend tests for channel address visibility, copy behavior, and disabled state in `web/tests/stream_edit.test.cjs`.

### Implementation for User Story 4

- [X] T025 [US4] Add realm-level `email_in_enabled`, `email_in_catch_all_channel`, and `email_in_allowed_remote_image_hosts` settings and their migration in `zerver/models/realms.py` and `zerver/migrations/`; implement the definitions in `data-model.md` (Realm and channel settings: `Realm.email_in_enabled`, `Realm.email_in_catch_all_channel`, `Realm.email_in_allowed_remote_image_hosts`).
- [X] T026 [US4] Add the channel `email_in_enabled` field and migration, then extend `GET /streams/{stream_id}/email_address` and `PATCH /streams/{stream_id}` for canonical address discovery and authorized channel enablement, preserving private-channel visibility and existing send-policy behavior in `zerver/models/streams.py`, `zerver/migrations/`, `zerver/views/streams.py`, and `zerver/openapi/zulip.yaml`; implement `data-model.md` (Realm and channel settings: `Stream.email_in_enabled`).
- [X] T027 [US4] Extend realm settings validation and update handling for feature enablement, catch-all channel, and approved image hosts in `zerver/views/realm.py`.
- [X] T028 [P] [US4] Add channel email-address and enablement controls to channel settings, with authorized copy behavior and disabled-state display, in `web/src/stream_edit.ts` and `web/templates/stream_settings/`.
- [X] T029 [P] [US4] Add administrator controls for realm email-in enablement, catch-all channel, and approved remote-image hosts in `web/src/settings_org.ts`.
- [X] T030 [US4] Route unmatched gateway-host recipients to the configured active review channel only after authenticated sender resolution and current posting authorization; mark the delivery as catch-all in `zerver/lib/email_mirror.py`.

**Checkpoint**: Administrators and channel managers can manage routes, and catch-all delivery remains permission checked and identifiable.

---

## Phase 7: User Story 5 - Understand delivery failures and activity (Priority: P3)

**Goal**: Trusted senders receive actionable safe errors, administrators can review delivery outcomes, inbound volume is limited, and retained raw MIME expires after seven days.

**Independent Test**: Submit trusted and untrusted failures, rate-limit excess mail, and accepted/catch-all messages. Confirm safe sender feedback only goes to authenticated identities, every outcome is reviewable, limits produce an actionable result, and raw MIME is deleted after seven days while audit metadata remains.

### Tests for User Story 5

- [X] T031 [US5] Add tests for safe authenticated bounces, no content-bearing bounce to an untrusted address, bounded excerpt rendering, and safe reason categories in `zerver/tests/test_email_mirror.py`.
- [X] T032 [P] [US5] Add tests for activity API authorization, cursor/time/outcome filtering, audit fields, catch-all markers, and exclusion of raw MIME and route tokens in `zerver/tests/test_realm.py`.
- [X] T033 [US5] Add tests for per-sender rate thresholds, actionable rate-limit outcomes, raw MIME expiry at seven days, and retained outcome records in `zerver/tests/test_email_mirror.py`.
- [X] T034 [P] [US5] Add frontend tests for administrator activity result fields and omission of raw MIME and secret-bearing addresses in `web/tests/settings_org.test.cjs`.

### Implementation for User Story 5

- [X] T035 [US5] Persist received, posted, rejected, bounced, and catch-all outcomes with sender, resolved account, destination, reason category, and timestamps in `zerver/lib/email_mirror.py` using `InboundEmailDelivery` fields from `data-model.md` (Inbound delivery).
- [X] T036 [US5] Send bounded, safely rendered delivery errors only to the authenticated sender and record failures without sending content to an unverified return address in `zerver/lib/email_mirror.py`.
- [X] T037 [US5] Enforce per-authenticated-sender Redis limits of 50 per minute, 120 per five minutes, and 600 per hour, returning and recording a concrete rejected or deferred outcome in `zerver/lib/email_mirror.py`.
- [X] T038 [US5] Store size-bounded raw MIME separately with `expires_at` set to receipt time plus seven days and add a cleanup command that removes expired raw content while retaining outcome records in `zerver/lib/email_mirror.py`, `zerver/models/email.py`, and `zerver/management/commands/cleanup_expired_inbound_email_content.py`.
- [X] T039 [US5] Add administrator-only cursor-paginated `GET /realm/email_in_activity` with optional time-range and outcome filters and safe audit fields in `zerver/views/realm.py` and `zerver/openapi/zulip.yaml`.
- [X] T040 [US5] Add an administrator activity view showing sender identity when known, destination, outcome, reason, catch-all status, and time without exposing raw content or route tokens in `web/src/settings_org.ts`.

**Checkpoint**: Operators can inspect outcomes and trusted senders get actionable results without leaking content to unverified addresses.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete documentation, API change records, and end-to-end validation guidance.

- [X] T041 [P] Document trusted MTA setup, global/pilot/realm/channel gates, catch-all configuration, remote-image policy, rate limits, and seven-day raw-content cleanup in `docs/production/email-gateway.md`.
- [X] T042 [P] Update the channel email-in help article with address discovery, posting eligibility, replies, supported content, and failure behavior in `starlight_help/src/content/docs/message-a-channel-by-email.mdx`.
- [X] T043 [P] Document channel and realm API changes and the activity endpoint in `zerver/openapi/zulip.yaml`; run `tools/create-api-changelog` and document the same changes in its generated `api_docs/unmerged.d/ZF-XXXXXX.md` entry.
- [X] T044 Validate all scenarios and API/UI checks in `specs/001-email-in-channel-posting/quickstart.md`, including security review of trusted ingress and remote-image safeguards.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes the disabled-by-default server settings.
- **Foundational (Phase 2)**: Depends on setup and blocks all stories. Route and delivery persistence plus trusted ingress metadata are shared prerequisites.
- **User Stories (Phases 3–7)**: Depend on the foundation. Implement in priority order: US1, US2, US3, US4, then US5. US1 and US2 share trusted identity and the gateway processing file; US3 depends on US1's message delivery path; US4 supplies user-facing route and catch-all controls; US5 completes outcomes, feedback, rate limiting, activity, and retention.
- **Polish (Phase 8)**: Depends on the stories whose behavior is documented and validated.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; independently delivers a new channel post using configured/enabled route state.
- **US2 (P1)**: Starts after US1 because both change `zerver/lib/email_mirror.py`; it reuses the notification reference and trusted identity helpers and can be validated independently from new-post routing.
- **US3 (P2)**: Starts after US1 because it extends the same send path; independently validates MIME and file behavior.
- **US4 (P2)**: Starts after Phase 2; configures route discovery and catch-all, and is independently testable through settings/API plus gateway fixtures.
- **US5 (P3)**: Starts after delivery paths exist; it completes outcome behavior used by every story. Its activity UI/API and cleanup can be developed independently once delivery records exist.

### Within Each User Story

- Implement and run the story's focused tests with the story behavior.
- Route and sender checks precede sends; send behavior precedes story-level integration.
- UI work depends on the corresponding API and setting fields.

### Parallel Opportunities

- T004 can be implemented alongside the route and delivery model tasks after T001 because it changes only trusted-ingress adapter files.
- US1, US2, and US3 have no safe same-story parallel pairs: their implementation and tests share `zerver/lib/email_mirror.py` or `zerver/tests/test_email_mirror.py`.
- US4 test tasks T021–T024 use separate test files and can run in parallel after the relevant API shapes are agreed. After T026 and T027, channel UI (T028) and realm admin UI (T029) use separate files and can proceed in parallel.
- In US5, activity API tests (T032) and activity UI tests (T034) use different files and can be prepared in parallel with T031/T033.
- Documentation tasks T041–T043 use different files and can proceed in parallel after the API shape is settled.

## Parallel Examples by User Story

### User Story 1

No safe within-story parallel pair: implementation tasks share `zerver/lib/email_mirror.py` and tests share `zerver/tests/test_email_mirror.py`.

### User Story 2

No safe within-story parallel pair: reply generation and inbound processing share gateway code and its focused integration tests.

### User Story 3

No safe within-story parallel pair: MIME, uploads, and remote-image processing share the gateway processing module and integration test module.

### User Story 4

```bash
Task: "Add API tests for channel address discovery in zerver/tests/test_streams.py"
Task: "Add realm settings tests in zerver/tests/test_realm.py"
Task: "Add catch-all gateway tests in zerver/tests/test_email_mirror.py"
Task: "Add channel address frontend tests in web/tests/stream_edit.test.cjs"
```

### User Story 5

```bash
Task: "Add activity API tests in zerver/tests/test_realm.py"
Task: "Add administrator activity UI tests in web/tests/settings_org.test.cjs"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2, including trusted MTA metadata and delivery persistence.
2. Complete Phase 3 and validate one authenticated authorized post, rejection cases, topic selection, and retry idempotency.
3. Keep the global feature switch disabled until the trusted ingress configuration and pilot allowlist are ready.

### Incremental Delivery

1. Add US1 for new channel posts as the first end-to-end increment.
2. Add US2 for notification replies while preserving current sender and permission checks.
3. Add US3 MIME content and attachment support, then US4 management and catch-all controls.
4. Add US5 feedback, activity review, limits, and raw-content expiry before pilot rollout.

## Notes

- `[P]` marks tasks that can run concurrently in different files without waiting on incomplete dependencies.
- `[US1]` through `[US5]` map directly to the prioritized stories in `spec.md`.
- The `data-model.md` field citations in model and behavior tasks are the canonical source for field constraints.
- Keep the feature disabled by default and require trusted ingress metadata before accepting mail.
