---
description: "Task list for Email-In Channel Posting"
---

# Tasks: Email-In Channel Posting

**Input**: Design documents from `/specs/001-email-in-channel-posting/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/email-gateway.md`, `quickstart.md`

**Tests**: Test tasks are included because the specification has mandatory independent test criteria and the plan requires backend, migration, frontend, and security-focused coverage.

**Organization**: Tasks are grouped by the four prioritized user stories. Each story has an independent test criterion; implementation follows the feature's real dependencies where reply, content, and administration workflows build on channel posting.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with another marked task because it uses different files and has no unfinished-task dependency.
- **[Story]**: User story the task implements or validates.
- Every task names the repository file or files to change.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Document the trusted gateway prerequisite for safe sender attribution.

- [X] T001 Document trusted-ingress authentication-result requirements, gateway-host configuration, and legacy-route compatibility in `docs/production/email-gateway.md`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish the trusted sender-authentication boundary and feature gates used by every inbound route.

**⚠️ CRITICAL**: Complete this phase before implementing user stories.

- [X] T002 Add tests for accepted trusted-ingress authentication results, missing or failing results, and sender-supplied forged authentication headers in `zerver/tests/test_email_mirror.py`.
- [X] T003 Parse authentication results only from configured trusted ingress and return the authenticated sender address in `zerver/lib/email_mirror_helpers.py`.
- [X] T004 Add realm and channel enablement settings and their online-safe initial migration in `zerver/models/realms.py`, `zerver/models/streams.py`, and `zerver/migrations/0819_email_in_channel_posting_settings.py`; use `specs/001-email-in-channel-posting/data-model.md` as the canonical definition for `Realm.email_in_enabled`, `Realm.email_in_catchall_channel`, `Realm.email_in_remote_image_hosts`, and `Stream.email_in_enabled`.

**Checkpoint**: Trusted sender-authentication results and the global/channel gates are available to all stories.

---

## Phase 3: User Story 1 - Post to a Channel by Email (Priority: P1) 🎯 MVP

**Goal**: Accept one current channel address, authenticate and authorize the sender, and post under a uniquely resolved member or channel-scoped external identity.

**Independent Test**: Send an authorized email to an enabled channel address and confirm exactly one post appears under the correct identity in the subject-derived topic. Verify private-channel permissions, external participant scope, disabled/stale routes, ambiguous identities, and spoofed senders create no unauthorized post.

### Tests for User Story 1

- [X] T005 [P] [US1] Add inbound gateway tests for current channel routes, subject-derived topics, private-channel permissions, stale/disabled routes, unique verified member attribution, and rejection of ambiguous or spoofed identities in `zerver/tests/test_email_mirror.py`.
- [X] T006 [P] [US1] Add tests for channel-manager authorization, external-address confirmation, revocation, and channel-only identity scope in `zerver/tests/test_subs.py`.

### Implementation for User Story 1

- [X] T007 [P] [US1] Add `ChannelInboundAddress` and `ChannelExternalParticipant` models in `zerver/models/streams.py`; use `specs/001-email-in-channel-posting/data-model.md` as the canonical definition for `ChannelInboundAddress.realm`, `ChannelInboundAddress.channel`, `ChannelInboundAddress.token`, `ChannelInboundAddress.created_by`, `ChannelInboundAddress.created_at`, `ChannelInboundAddress.revoked_at`, `ChannelExternalParticipant.realm`, `ChannelExternalParticipant.channel`, `ChannelExternalParticipant.email`, `ChannelExternalParticipant.display_name`, `ChannelExternalParticipant.email_confirmed_at`, `ChannelExternalParticipant.verification_token_hash`, `ChannelExternalParticipant.verification_expires_at`, `ChannelExternalParticipant.authorized_by`, `ChannelExternalParticipant.authorized_at`, `ChannelExternalParticipant.revoked_at`, and `ChannelExternalParticipant.email_notifications_enabled`.
- [X] T008 [P] [US1] Add the nullable external sender relation to the message model in `zerver/models/messages.py`; use `specs/001-email-in-channel-posting/data-model.md` as the canonical definition for `Message.external_sender`.
- [X] T009 [US1] Add an additive, rolling-deploy-safe migration for the channel inbound address, external participant, and external sender schema in `zerver/migrations/0820_email_in_channel_posting_identities.py` (depends on T007 and T008).
- [X] T010 [US1] Implement channel address creation, rotation, external participant authorization, confirmation, and revocation actions in `zerver/actions/streams.py`.
- [X] T011 [US1] Extend the shared inbound processing path to decode current channel routes, uniquely resolve verified member or confirmed external identities, recheck current channel posting permission and both feature gates, and create the post in `zerver/lib/email_mirror.py`.
- [X] T012 [US1] Implement `GET`/`PATCH /streams/{stream_id}/inbound_email_address`, `GET`/`POST /streams/{stream_id}/email_participants`, and `DELETE /streams/{stream_id}/email_participants/{participant_id}` with channel-manager permission checks in `zerver/views/streams.py`.
- [X] T013 [US1] Serialize the optional external sender object while preserving existing `sender_id` behavior in `zerver/lib/message_cache.py`.
- [X] T014 [US1] Render the external sender identity on channel messages in `web/src/message_list_view.ts` and `web/templates/message_body.hbs`.

**Checkpoint**: Member and explicitly authorized external senders can post by email without gaining channel access from possession of the address.

---

## Phase 4: User Story 2 - Reply to a Channel Message by Email (Priority: P2)

**Goal**: Issue participant-bound reply addresses for channel notifications and route valid replies to the referenced message's topic.

**Independent Test**: Reply to a channel notification from the bound verified identity and confirm one message appears in the referenced topic. Confirm mismatched, revoked, unavailable, and unauthorized reply routes create no post, while direct-message reply behavior remains intact.

### Tests for User Story 2

- [X] T015 [US2] Add tests for member and external participant reply tokens, sender mismatch, revoked/unavailable references, current permission checks, old channel reply-token identity matching, and unchanged direct-message replies in `zerver/tests/test_email_mirror.py`.

### Implementation for User Story 2

- [X] T016 [US2] Add the channel notification reply-address model in `zerver/models/scheduled_jobs.py`; use `specs/001-email-in-channel-posting/data-model.md` as the canonical definition for `ChannelEmailReplyAddress.message`, `ChannelEmailReplyAddress.user_profile`, `ChannelEmailReplyAddress.external_participant`, `ChannelEmailReplyAddress.token`, `ChannelEmailReplyAddress.created_at`, and `ChannelEmailReplyAddress.revoked_at`.
- [X] T017 [US2] Add an additive migration for channel reply addresses in `zerver/migrations/0821_channel_email_reply_addresses.py` (depends on T016).
- [X] T018 [US2] Generate channel reply addresses bound to the notified message and eligible member or opted-in external participant in `zerver/lib/email_notifications.py`.
- [X] T019 [US2] Resolve channel reply tokens, enforce the bound authenticated identity and current posting permission, and preserve legacy direct-message reply routing in `zerver/lib/email_mirror.py`.

**Checkpoint**: Authorized replies land in the referenced message's topic and cannot be redirected by an unbound sender.

---

## Phase 5: User Story 3 - Share Email Content Reliably (Priority: P3)

**Goal**: Convert supported email text, HTML, attachments, and images into readable, safe Zulip message content without partial delivery.

**Independent Test**: Send plain text, HTML, supported attachments, inline images, an approved remote image, and a disallowed/private-network image reference. Confirm readable content and supported media are available, unsafe images are not fetched, and conversion failures leave no partial message or orphan upload.

### Tests for User Story 3

- [X] T020 [US3] Add MIME conversion, attachment limits, atomic failure, inline image, allowlisted remote image, redirect, private-network, timeout, and graceful image-failure tests in `zerver/tests/test_email_mirror.py`.

### Implementation for User Story 3

- [X] T021 [US3] Extend inbound MIME conversion to preserve readable text and HTML, apply existing upload limits, and avoid committing partial messages or orphan uploads on required-content failure in `zerver/lib/email_mirror.py`.
- [X] T022 [US3] Implement remote-image retrieval with exact host allowlisting, destination validation before and after redirects, and bounded redirect, byte, and timeout limits in `zerver/lib/email_mirror_images.py`.
- [X] T023 [US3] Integrate approved inline and remote image handling with inbound message construction while retaining useful text when image retrieval fails in `zerver/lib/email_mirror.py`.

**Checkpoint**: Supported content is available safely, and optional image failures do not discard valid text.

---

## Phase 6: User Story 4 - Manage Channel Addresses and Misaddressed Mail (Priority: P4)

**Goal**: Let managers and administrators configure email-in, manage addresses, route eligible unknown destinations to catch-all, and review restricted delivery outcomes.

**Independent Test**: View/copy and disable a channel address, configure catch-all and submit an unknown route, submit a stale known route, trigger a sender rate limit, and review the resulting administrator audit entries. Confirm stale routes never reach catch-all and unauthorized users cannot view audit data.

### Tests for User Story 4

- [X] T024 [US4] Add tests for realm and channel setting permissions, address retrieval and rotation, unknown-route catch-all behavior, stale-route rejection, rate limiting, delivery audit outcomes, audit access controls, and metadata-only audit contents in `zerver/tests/test_email_mirror.py` and `zerver/tests/test_realm.py`.
- [X] T025 [US4] Add API tests for manager settings operations and administrator-only catch-all, remote-image-host, and audit operations in `zerver/tests/test_realm.py`.
- [X] T026 [P] [US4] Add channel settings UI tests for viewing/copying and enabling/disabling the channel address in `web/tests/stream_edit.test.cjs`.

### Implementation for User Story 4

- [X] T027 [US4] Add the metadata-only inbound delivery audit model in `zerver/models/email_mirror.py`; use `specs/001-email-in-channel-posting/data-model.md` as the canonical definition for `InboundEmailDeliveryAudit.received_at`, `InboundEmailDeliveryAudit.sender_email`, `InboundEmailDeliveryAudit.resolved_user`, `InboundEmailDeliveryAudit.external_participant`, `InboundEmailDeliveryAudit.channel`, `InboundEmailDeliveryAudit.outcome`, `InboundEmailDeliveryAudit.reason_code`, and `InboundEmailDeliveryAudit.transport_id`.
- [X] T028 [US4] Add an additive migration for inbound delivery audit records and their query indexes in `zerver/migrations/0822_inbound_email_delivery_audit.py` (depends on T027).
- [X] T029 [US4] Route eligible unknown gateway-host destinations through the configured catch-all, identify catch-all posts, and reject recognized stale route tombstones in `zerver/lib/email_mirror_server.py` and `zerver/lib/email_mirror.py`.
- [X] T030 [US4] Apply normalized per-sender rate limits and write bounded metadata audit outcomes for accepted, rejected, bounced, and catch-all deliveries in `zerver/lib/email_mirror.py`.
- [X] T031 [US4] Implement `GET`/`PATCH /realm/email_in_settings` for the global gate, catch-all channel, and approved remote-image hosts with administrator checks and configuration audit actions in `zerver/actions/realm_settings.py` and `zerver/views/realm.py`.
- [X] T032 [US4] Implement the administrator-only `GET /realm/email_in_audit` query endpoint in `zerver/views/realm.py`.
- [X] T033 [US4] Add channel address view/copy, enable/disable, and rotation controls to the channel settings UI in `web/src/stream_edit.ts`.
- [X] T034 [US4] Add realm email-in, catch-all, and approved remote-image-host controls to the existing realm settings module `web/src/settings_org.ts` (the planned `web/src/settings/realm_settings.ts` file does not exist in this repository).

**Checkpoint**: Administrators can operate email-in and find outcomes; channel managers can manage channel addresses; catch-all does not absorb stale routes.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Publish the API and user documentation and validate the end-to-end scenarios.

- [X] T035 [P] Document the inbound address, participant authorization, realm settings, audit API, and optional external sender response in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-9e31b5.md`.
- [X] T036 [P] Update channel email-in instructions, address management, external participant behavior, and troubleshooting guidance in `starlight_help/src/content/docs/message-a-channel-by-email.mdx`.
- [X] T037 Validate the completed member, external participant, reply, content, catch-all, rate-limit, audit, and stale-route workflows in `specs/001-email-in-channel-posting/quickstart.md`.
- [X] T038 Update deployment and operations guidance for trusted ingress, rollout compatibility, catch-all, rate limiting, audit access, safe remote images, and non-retention of raw mail in `docs/production/email-gateway.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; documents the required ingress trust boundary.
- **Foundational (Phase 2)**: Depends on setup. Sender-authentication parsing and feature gates block all story implementation.
- **User Stories (Phases 3–6)**: Depend on Phase 2. User Story 1 establishes authenticated channel posting and external identity; User Story 2 depends on that identity and posting path. User Story 3 also depends on the inbound posting path. User Story 4 depends on route recognition and settings from earlier work.
- **Polish (Phase 7)**: Depends on the relevant story implementation being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on another story. This is the MVP.
- **User Story 2 (P2)**: Depends on User Story 1's participant identity and inbound route processing.
- **User Story 3 (P3)**: Depends on User Story 1's inbound message construction; can proceed alongside User Story 2 after User Story 1.
- **User Story 4 (P4)**: Depends on User Story 1's address records and route checks. Catch-all, audit, and rate-limit work can proceed alongside User Stories 2 and 3 after User Story 1 where files do not overlap.

### Within Each User Story

- Write the story tests before implementing the behavior they cover.
- Add models before migrations; migrations before actions and API use.
- Keep external identity resolution and permission checks in the shared inbound processing boundary.
- Complete the core story path before settings, API documentation, and user-facing documentation polish.

### Parallel Opportunities

- In Phase 2, T004 can proceed alongside T002/T003 because it changes model and migration files while the authentication parser uses `zerver/lib/email_mirror_helpers.py`.
- In User Story 1, T007 and T008 touch separate model files; T005 and T006 cover separate test modules.
- After User Story 1, User Stories 2 and 3 can be developed in parallel, subject to the shared `zerver/lib/email_mirror.py` integration points.
- In User Story 4, T025 and T026 cover separate test files. Documentation tasks T035 and T036 can proceed in parallel after the corresponding API and user-facing behavior is settled.

## Parallel Example: User Story 1

```text
Task T005: Add inbound gateway and sender attribution tests in zerver/tests/test_email_mirror.py
Task T006: Add external participant authorization and scope tests in zerver/tests/test_subs.py

After tests are in place:
Task T007: Add channel address and external participant models in zerver/models/streams.py
Task T008: Add external sender relation in zerver/models/messages.py
```

## Parallel Example: User Stories 2 and 3

```text
After User Story 1 is complete:
Task T015: Add reply route tests in zerver/tests/test_email_mirror.py, then implement T016–T019
Task T020: Add content and image tests in zerver/tests/test_email_mirror.py, then implement T021–T023
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete User Story 1, including its tests, channel route, sender authentication, scoped external identity, and message serialization.
3. Validate User Story 1 independently against its acceptance scenarios.
4. Deliver the P1 member and external-participant channel posting workflow as the first usable increment.

### Incremental Delivery

1. Complete User Story 1 as the posting MVP.
2. Add User Story 2 for notification replies.
3. Add User Story 3 for attachments and safe image handling.
4. Add User Story 4 for settings, catch-all routing, rate limits, and audit review.
5. Complete API/help/deployment documentation and quickstart validation.

### Parallel Team Strategy

1. Complete trusted-ingress and shared feature-gate prerequisites.
2. Implement User Story 1 as the shared posting foundation.
3. After User Story 1, split reply handling (User Story 2) and content handling (User Story 3) across contributors, coordinating edits to `zerver/lib/email_mirror.py`.
4. Develop User Story 4 operations in parallel where changes do not overlap the shared gateway processing path.

## Notes

- Every checklist task has a sequential ID, applicable parallel/story labels, and at least one explicit repository file path.
- Model tasks cite each constrained field against its canonical `Entity.field` definition in `data-model.md`.
- Raw inbound content is not persisted; audit work stores delivery metadata only.
- Additive migrations must remain safe during rolling Cloud deployments and preserve legacy addresses and direct-message reply behavior.
