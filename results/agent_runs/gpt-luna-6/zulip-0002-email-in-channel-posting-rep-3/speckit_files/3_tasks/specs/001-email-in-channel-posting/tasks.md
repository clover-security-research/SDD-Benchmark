---

description: "Task list for Email-In Channel Posting"
---

# Tasks: Email-In Channel Posting

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Include backend, API/settings, and frontend verification tasks because the plan and quickstart specify these coverage areas.

**Organization**: Tasks are grouped by user story so each story can be implemented and verified as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks marked [P] because they touch different files and have no incomplete dependencies.
- **[Story]**: User story label for story-specific tasks.
- Each task names the implementation or test file it changes.

## Path Conventions

- Zulip server code and tests use `zerver/`.
- Web client and tests use `web/`.
- API documentation uses `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/`.
- Feature documentation uses `starlight_help/src/content/docs/` and `docs/production/`.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configure the trusted inbound gateway prerequisites required before feature delivery can be enabled.

- [ ] T001 Add configured gateway-host-to-realm mapping and trusted identity assertion settings with startup validation in `zerver/management/commands/email_server.py` and `zerver/lib/email_mirror_server.py` (canonical field: `data-model.md` — `Realm.email_gateway_host`).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish the trusted identity boundary and persistent state needed by every user story.

- [ ] T002 Add inbound gateway tests for missing, untrusted, and failed sender-authentication assertions and assertion propagation to the worker in `zerver/tests/test_email_mirror.py`.
- [ ] T003 [P] Add a protected ingress identity validation and queue handoff in `zerver/lib/email_mirror_server.py`; reject sender-authentication metadata not asserted by the configured trusted gateway.
- [ ] T004 Add model and migration tests for unique delivery keys, terminal outcomes, and raw-message expiry in `zerver/tests/test_email_mirror.py`.
- [ ] T005 [P] Add realm configuration, per-channel address, delivery audit/idempotency, and restricted raw-message models with migrations in `zerver/models/realms.py`, `zerver/models/streams.py`, and `zerver/migrations/`; implement automatic raw-payload expiry in `zerver/management/commands/email_mirror.py`. Cite canonical field definitions in `data-model.md`: `Realm.email_in_enabled`, `Realm.email_in_default_channel`, `Realm.email_in_trusted_image_hosts`, `Realm.email_gateway_host`; `ChannelInboundEmailAddress.channel`, `ChannelInboundEmailAddress.token`, `ChannelInboundEmailAddress.enabled`, `ChannelInboundEmailAddress.created_at`, `ChannelInboundEmailAddress.updated_at`; `EmailGatewayDelivery.delivery_key`, `EmailGatewayDelivery.realm`, `EmailGatewayDelivery.sender_email`, `EmailGatewayDelivery.sender`, `EmailGatewayDelivery.channel`, `EmailGatewayDelivery.outcome`, `EmailGatewayDelivery.duplicate_count`, `EmailGatewayDelivery.message`, `EmailGatewayDelivery.received_at`, `EmailGatewayDelivery.is_catch_all`; `RawInboundEmail.delivery_record`, `RawInboundEmail.raw_mime`, `RawInboundEmail.received_at`, `RawInboundEmail.expires_at`.

**Checkpoint**: Trusted ingress identity and shared persistence are ready; user-story work can proceed.

---

## Phase 3: User Story 1 - Post to a Channel by Email (Priority: P1) 🎯 MVP

**Goal**: An eligible, authenticated sender can post to an enabled channel address under their own account and in the normalized subject topic.

**Independent Test**: Deliver authenticated mail to an enabled public and private channel address; verify exactly one message appears as the uniquely matched sender in the expected topic, and unauthorized or ambiguous senders create no message.

### Tests for User Story 1

- [ ] T006 [P] [US1] Add direct-post tests in `zerver/tests/test_email_mirror.py` for unique account resolution, public/private channel permissions, ambiguous or ineligible identities, normalized subjects, empty-subject fallback, and safe error behavior.
- [ ] T007 [US1] Add idempotency, audit outcome, sender rate-limit, and no-partial-post tests in `zerver/tests/test_email_mirror.py`.

### Implementation for User Story 1

- [ ] T008 [US1] Implement case-insensitive, exact `UserProfile.delivery_email` resolution within the host-selected realm and reject zero or multiple eligible matches in `zerver/lib/email_mirror.py` (canonical field: `data-model.md` — `Authenticated Sender Identity.delivery_email`).
- [ ] T009 [US1] Implement channel address encode/decode and direct route resolution with token, realm, active-channel, and enabled-state checks in `zerver/lib/email_mirror_helpers.py` and `zerver/lib/email_mirror.py` (canonical fields: `data-model.md` — `ChannelInboundEmailAddress.channel`, `ChannelInboundEmailAddress.token`, `ChannelInboundEmailAddress.enabled`).
- [ ] T010 [US1] Normalize repeated `Re:`/`Fwd:` prefixes, reject unusable topic characters, and use the `Email` fallback for new direct posts in `zerver/lib/email_mirror.py`.
- [ ] T011 [US1] Post direct inbound messages through Zulip message-send actions after rechecking current channel access and posting permission in `zerver/lib/email_mirror.py`.
- [ ] T012 [US1] Enforce the configured Redis-backed per-sender rate limit and send bounded error mail quoting the original content only to a safely authenticated sender in `zerver/lib/email_mirror.py`.
- [ ] T013 [US1] Claim the unique delivery key before posting, prevent concurrent duplicate posts, and persist sender, target, outcome, timestamp, and safe error code in `zerver/lib/email_mirror.py` (canonical fields: `data-model.md` — `EmailGatewayDelivery.delivery_key`, `EmailGatewayDelivery.sender`, `EmailGatewayDelivery.channel`, `EmailGatewayDelivery.outcome`, `EmailGatewayDelivery.received_at`, `EmailGatewayDelivery.duplicate_count`).

**Checkpoint**: Direct posts work independently, including authorization, retry safety, and safe failure handling.

---

## Phase 4: User Story 2 - Reply to a Channel Message by Email (Priority: P2)

**Goal**: A verified recipient can reply to a notification address and post under the intended identity in the referenced message's current topic.

**Independent Test**: Reply to a notification from its intended verified account and confirm attribution and topic; verify a different sender, revoked permission, disabled feature, or unavailable message creates no post.

### Tests for User Story 2

- [ ] T014 [P] [US2] Add reply-address tests in `zerver/tests/test_email_mirror.py` for intended sender matching, mismatched sender rejection, old notification tokens, current topic lookup, current permissions, and invalid or revoked contexts.

### Implementation for User Story 2

- [ ] T015 [US2] Generate per-notification `reply+<token>` addresses using existing reply context in `zerver/lib/email_notifications.py` and `zerver/lib/email_mirror.py` (canonical fields: `data-model.md` — `Reply Context.email_token`, `Reply Context.user_profile`, `Reply Context.message`).
- [ ] T016 [US2] Resolve replies against the existing `MissedMessageEmailAddress`, require the trusted sender to match its intended user, recheck realm/channel gates and current send permission, and post to the referenced message's current topic in `zerver/lib/email_mirror.py` (canonical fields: `data-model.md` — `Reply Context.email_token`, `Reply Context.user_profile`, `Reply Context.message`, `Reply Context.timestamp`, `Reply Context.times_used`).
- [ ] T017 [US2] Record successful and rejected reply delivery outcomes without storing message bodies in the audit record in `zerver/lib/email_mirror.py` (canonical fields: `data-model.md` — `EmailGatewayDelivery.outcome`, `EmailGatewayDelivery.message`, `EmailGatewayDelivery.received_at`).

**Checkpoint**: Notification replies preserve sender identity and topic while honoring current access rules.

---

## Phase 5: User Story 3 - Manage and Share Channel Email Addresses (Priority: P2)

**Goal**: Channel and organization administrators can configure email-in; authorized channel posters can view and share the address; unmatched mail follows the configured catch-all policy.

**Independent Test**: Enable the organization feature, view and copy an address as an authorized channel poster, enable/disable or rotate it as a channel administrator, and verify catch-all routing and rejection behavior for unmatched, disabled, and inaccessible destinations.

### Tests for User Story 3

- [ ] T018 [P] [US3] Add backend tests for channel address reads, enable/disable and rotation authorization, realm email-in settings, and catch-all routing in `zerver/tests/test_subs.py`, `zerver/tests/test_realm.py`, and `zerver/tests/test_email_mirror.py`.
- [ ] T019 [P] [US3] Add channel and organization settings UI tests for address visibility, copy behavior, feature-off state, administrator controls, catch-all selection, and trusted image host configuration in `web/tests/stream_edit.test.cjs` and `web/tests/settings_org.test.cjs`.

### Implementation for User Story 3

- [ ] T020 [P] [US3] Implement authenticated channel address read, enable/disable, and token rotation endpoints with current access checks in `zerver/views/streams.py` and `zerver/actions/streams.py` (canonical fields: `data-model.md` — `ChannelInboundEmailAddress.channel`, `ChannelInboundEmailAddress.token`, `ChannelInboundEmailAddress.enabled`, `ChannelInboundEmailAddress.created_at`, `ChannelInboundEmailAddress.updated_at`).
- [ ] T021 [P] [US3] Expose and validate organization enablement, active same-realm catch-all selection, and normalized trusted image host settings for organization administrators in `zerver/views/realm.py`; select an existing `#email` channel initially when present, otherwise require an administrator to select a catch-all (canonical fields: `data-model.md` — `Realm.email_in_enabled`, `Realm.email_in_default_channel`, `Realm.email_in_trusted_image_hosts`).
- [ ] T022 [US3] Route only otherwise-unmatched recipients to the configured catch-all after sender authentication and current channel permission checks; reject known disabled or invalid-token addresses without fallback in `zerver/lib/email_mirror.py` (canonical fields: `data-model.md` — `Realm.email_in_default_channel`, `ChannelInboundEmailAddress.enabled`, `EmailGatewayDelivery.is_catch_all`).
- [ ] T023 [US3] Add address display, copy, enable/disable, and rotation controls to channel settings, plus organization email-in, catch-all, and trusted image host controls in `web/src/stream_edit.ts`, `web/src/admin.ts`, `web/src/settings_org.ts`, and `web/templates/settings/organization_settings_admin.hbs`.
- [ ] T024 [US3] Document the channel address and organization settings endpoints and add the matching double-entry API changelog in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/`.

**Checkpoint**: Administrators control address availability and catch-all policy; authorized posters can retrieve and share addresses.

---

## Phase 6: User Story 4 - Send Email Content and Attachments into a Channel (Priority: P3)

**Goal**: Readable email text, supported attachments, inline images, and approved remote images are available in the channel without partial posts on hard-limit failures.

**Independent Test**: Deliver representative plain-text and HTML messages with named attachments, CID images, trusted and untrusted remote images, malformed MIME, and oversized content; verify supported content is accessible and rejected messages leave no partial post.

### Tests for User Story 4

- [ ] T025 [P] [US4] Add MIME, attachment, CID image, trusted-host, malformed-message, oversize, and no-orphaned-upload tests in `zerver/tests/test_email_mirror.py`.

### Implementation for User Story 4

- [ ] T026 [US4] Preserve readable plain-text and converted HTML bodies, upload supported named attachments through existing Zulip upload helpers, and map MIME Content-ID references to uploaded image URLs in `zerver/lib/email_mirror.py`.
- [ ] T027 [US4] Fetch remote images only from organization-approved hosts with URL normalization, DNS/IP and redirect checks, and strict timeout, redirect, byte, and image-format limits in `zerver/lib/email_mirror.py` (canonical field: `data-model.md` — `Realm.email_in_trusted_image_hosts`).
- [ ] T028 [US4] Validate message and upload limits before creating the channel post; omit unsupported or inaccessible optional images while retaining valid text, and clean up any staged uploads on rejection in `zerver/lib/email_mirror.py`.

**Checkpoint**: Supported content is available through Zulip's normal message and attachment experience; hard failures are atomic.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete operator and user guidance, and run the focused end-to-end validation described in quickstart.md.

- [ ] T029 Update the existing email-in help article and production gateway guide with trusted-ingress setup, address sharing, permissions, catch-all, image trust, and retention behavior in `starlight_help/src/content/docs/message-a-channel-by-email.mdx` and `docs/production/email-gateway.md`.
- [ ] T030 Run the backend, API/settings, Node, and manual gateway/UI scenarios from `specs/001-email-in-channel-posting/quickstart.md`; record completion against its direct-post, reply, content, settings, catch-all, rate-limit, idempotency, and retention checks.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 establishes the trusted host and identity configuration required by the gateway.
- **Foundational (Phase 2)**: Depends on T001; trusted ingress and shared state block all user stories.
- **User Stories (Phases 3–6)**: Depend on Phase 2. US1 is the core deliverable; US2 and US3 are P2 increments; US4 is P3.
- **Polish (Phase 7)**: Depends on the user stories selected for delivery.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another user story. This is the MVP.
- **US2 (P2)**: Starts after Phase 2; uses existing reply context and the shared verified identity boundary, but is independently testable.
- **US3 (P2)**: Starts after Phase 2; settings and catch-all UI/API can be implemented independently, while catch-all delivery uses the shared worker and delivery record.
- **US4 (P3)**: Starts after Phase 2 and extends the content processing used by US1; complete US1's direct-post path before integrating content processing.

### Within Each User Story

- Write the story's specified backend/frontend tests before its implementation tasks.
- Add shared fields and schema before worker operations use them.
- Apply current authorization immediately before message creation.
- Validate through the story's Independent Test before advancing the implementation scope.

### Parallel Opportunities

- T002 and T004 use the same backend test module and should be completed in sequence. After their respective tests, the ingress boundary (T003) and persistence (T005) can proceed in parallel because they change separate implementation files.
- After Phase 2, US2 reply work, US3 settings/UI work, and US1 direct delivery work can proceed in parallel across separate files; US4 content processing depends on the US1 posting path.
- In US3, frontend tests (T019) can proceed in parallel with backend settings tests (T018); after those tests, backend endpoints/settings (T020–T021) and frontend settings work (T023) use distinct files.

## Parallel Example: User Story 3

```bash
# After Phase 2, work on independent settings surfaces:
Task: "Add channel address and organization settings tests in zerver/tests/test_subs.py and zerver/tests/test_realm.py"
Task: "Add channel and organization settings UI tests in web/tests/stream_edit.test.cjs and web/tests/settings_org.test.cjs"

# After tests are in place, backend and frontend implementation touch separate files:
Task: "Implement channel and organization settings in zerver/views/streams.py, zerver/actions/streams.py, and zerver/views/realm.py"
Task: "Add channel and organization email-in controls in web/src/stream_edit.ts, web/src/admin.ts, web/src/settings_org.ts, and web/templates/settings/organization_settings_admin.hbs"
```

## Parallel Example: User Story 1

```bash
# After Phase 2, the direct-post backend tests can proceed alongside the independent settings UI tests:
Task: "Add direct-post tests in zerver/tests/test_email_mirror.py"
Task: "Add channel and organization settings UI tests in web/tests/stream_edit.test.cjs and web/tests/settings_org.test.cjs"
```

## Parallel Example: User Story 2

```bash
# After Phase 2, reply tests and settings UI tests touch separate test files:
Task: "Add reply-address tests in zerver/tests/test_email_mirror.py"
Task: "Add channel and organization settings UI tests in web/tests/stream_edit.test.cjs and web/tests/settings_org.test.cjs"
```

## Parallel Example: User Story 4

```bash
# After Phase 2, content-processing tests and settings UI tests touch separate test files:
Task: "Add MIME and attachment tests in zerver/tests/test_email_mirror.py"
Task: "Add channel and organization settings UI tests in web/tests/stream_edit.test.cjs and web/tests/settings_org.test.cjs"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2, including the trusted ingress identity boundary and durable delivery/idempotency state.
2. Complete Phase 3: direct channel posting with current permission checks, subject normalization, rate limiting, safe failures, and retry safety.
3. Validate the US1 Independent Test using the backend email-mirror scenarios in quickstart.md.
4. Deliver the P1 direct-post flow as the MVP; then add US2 replies and US3 administration before the P3 content enhancements.

### Incremental Delivery

1. Setup and foundational state make authenticated routing safe.
2. US1 enables attributed direct posts.
3. US2 enables authenticated notification replies; US3 makes address management and catch-all routing operable.
4. US4 adds content fidelity and approved remote images.
5. Complete the quickstart validation and documentation updates for the selected release scope.

## Notes

- `[P]` is used only for work in distinct files that can proceed without unfinished dependencies.
- Story labels map directly to the priorities in `spec.md`.
- Data model constraint citations identify the canonical field definition in `data-model.md`; tasks should implement those definitions without duplicating constraint prose.
- Existing `ChannelEmailAddress` behavior and legacy reply decoding remain covered while the authenticated route is introduced.
