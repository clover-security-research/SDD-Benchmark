---

description: "Task list for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/host-identity-and-embed-api.md`, and `quickstart.md`

**Tests**: Include test implementation tasks because the feature quickstart specifies focused RSpec and QUnit suites and end-to-end validation scenarios.

**Organization**: Tasks are grouped by the six prioritized user stories so each story can be implemented and validated as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: The task works in separate files and has no dependency on an incomplete task in its phase.
- **[Story]**: User story label from `spec.md`.
- Every task names the implementation or test file paths it changes.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the site-level switches required to keep the feature disabled by default and configure its shared limits.

- [ ] T001 Add `embedded_conversations_enabled`, credential age, minimum trust level, and feed polling settings with defaults and validation in `config/site_settings.yml` and their descriptions in `config/locales/server.en.yml`; follow Site Settings definitions for `embedded_conversations_enabled`, `embedded_conversations_token_max_age_hours`, `embedded_conversations_min_trust_level`, and `embedded_conversations_feed_polling_interval_minutes` in `specs/001-embedded-conversations/data-model.md`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add shared persistence and model relationships required before story-specific endpoints and interfaces.

- [ ] T002 Add the host and topic ownership columns in `db/migrate/20261222000001_add_embedded_conversations_host_settings.rb`: implement `EmbeddableHost.team_group_id`, `EmbeddableHost.comments_enabled`, `EmbeddableHost.signin_url`, `EmbeddableHost.feed_url`, `EmbeddableHost.allow_private_network`, `EmbeddableHost.current_signing_key`, `EmbeddableHost.previous_signing_key`, `EmbeddableHost.previous_signing_key_expires_at`, and `TopicEmbed.embeddable_host_id` as defined in `specs/001-embedded-conversations/data-model.md`.
- [ ] T003 Add host-reader, feed-check, and daily-reader tables and indexes in `db/migrate/20261222000002_create_embedded_conversation_records.rb`, implementing `EmbeddableHostReader.embeddable_host_id`, `EmbeddableHostReader.external_id`, `EmbeddableHostReader.user_id`, `EmbeddableHostReader.last_authenticated_at`, `EmbeddableHostReader.avatar_url_digest`, `EmbeddableHostFeedCheck.embeddable_host_id`, `EmbeddableHostFeedCheck.checked_at`, `EmbeddableHostFeedCheck.status`, `EmbeddableHostFeedCheck.entry_count`, `EmbeddableHostFeedCheck.excerpt`, `EmbeddableHostFeedCheck.details`, `EmbeddableHostDailyReader.embeddable_host_id`, `EmbeddableHostDailyReader.day`, `EmbeddableHostDailyReader.reader_digest`, and `EmbeddableHostDailyReader.continued_at` exactly as constrained in `specs/001-embedded-conversations/data-model.md`.
- [ ] T004 Add model associations, validations, encryption, and indexes for host and topic ownership in `app/models/embeddable_host.rb`, `app/models/topic_embed.rb`, `app/models/embeddable_host_reader.rb`, `app/models/embeddable_host_feed_check.rb`, and `app/models/embeddable_host_daily_reader.rb`; implement the canonical field rules for `EmbeddableHost.team_group_id`, `EmbeddableHost.comments_enabled`, `EmbeddableHost.signin_url`, `EmbeddableHost.feed_url`, `EmbeddableHost.allow_private_network`, `EmbeddableHost.current_signing_key`, `EmbeddableHost.previous_signing_key`, `EmbeddableHost.previous_signing_key_expires_at`, `TopicEmbed.embeddable_host_id`, and all fields of the three new entities in `specs/001-embedded-conversations/data-model.md`.
- [ ] T005 Add shared host-scoped embed-token authentication and topic association checks in `app/services/embedded_conversations/embed_token.rb`, `app/controllers/concerns/embedded_conversations/authentication.rb`, and `config/routes.rb`; reject disabled-feature requests, wrong host/topic scope, and unauthorized origins in accordance with `specs/001-embedded-conversations/contracts/host-identity-and-embed-api.md`.

**Checkpoint**: Feature settings, persistence, model relationships, and shared request scope are ready for story implementation.

---

## Phase 3: User Story 1 - Sign in and join the article conversation (Priority: P1)

**Goal**: Let host-authenticated readers use their linked forum identity to read, comment, edit/delete eligible comments, and open the full discussion; retain a visitor sign-in path.

**Independent Test**: Use the scenarios in `spec.md` and `quickstart.md`: resolve a valid host identity to an existing or newly created user, post and immediately see a comment, follow the visitor sign-in route, and open the same topic as the same forum account. Invalid or expired credentials must remain visitors.

### Tests for User Story 1

- [ ] T006 [P] [US1] Add request and identity service coverage for credential validation, linking/account creation, scoped tokens, and comment operations in `spec/requests/embed_conversations_controller_spec.rb` and `spec/services/embeddable_host_reader_authenticator_spec.rb`.
- [ ] T007 [P] [US1] Add browser coverage for identity exchange, visitor sign-in, comment creation, and immediate comment rendering in `frontend/discourse/tests/acceptance/embedded-conversations-test.js`.
- [ ] T008 [P] [US1] Add request coverage for single-use full-discussion tickets, expiry, and replay rejection in `spec/requests/embed_session_handoff_spec.rb`.

### Implementation for User Story 1

- [ ] T009 [P] [US1] Implement host JWT claim/signature/age validation and serialized identity linking or account creation by verified email in `app/services/embeddable_host_reader_authenticator.rb` and `app/services/embeddable_host_reader_linker.rb`.
- [ ] T010 [US1] Add `POST /embed/identity` exchange, exact-origin validation, reader response, and scoped bearer issuance in `app/controllers/embed_conversations_controller.rb` and `config/routes.rb`, following `specs/001-embedded-conversations/contracts/host-identity-and-embed-api.md`.
- [ ] T011 [P] [US1] Queue safe avatar refreshes when the host reader avatar digest changes in `app/jobs/refresh_embeddable_host_reader_avatar.rb` and `app/services/embeddable_host_reader_avatar_refresher.rb`; persist only the digest described by `EmbeddableHostReader.avatar_url_digest` in `specs/001-embedded-conversations/data-model.md`.
- [ ] T012 [US1] Implement host/topic-scoped conversation reads and Markdown post creation using ordinary post validation in `app/controllers/embed_conversations_controller.rb` and `app/services/embedded_conversations/create_post.rb`; return the created post for immediate rendering as required by the API contract.
- [ ] T013 [US1] Implement scoped editing and deletion of the current reader's own posts using existing edit/deletion eligibility in `app/controllers/embed_conversations_controller.rb` and `app/services/embedded_conversations/update_post.rb`.
- [ ] T014 [US1] Implement one-time top-level session handoff ticket creation and atomic redemption in `app/controllers/embed_session_tickets_controller.rb`, `app/services/embedded_conversations/session_ticket.rb`, and `config/routes.rb`; bind redemption to the scoped user/topic and reject arbitrary return URLs.
- [ ] T015 [US1] Add iframe identity exchange, scoped bearer use, comment composer, immediate response rendering, and existing edit/delete affordances in `frontend/discourse/app/lib/embedded-conversations.js`, `frontend/discourse/app/components/embedded-conversation.gjs`, and `app/assets/stylesheets/embed.scss`.
- [ ] T016 [US1] Add configured host sign-in destination/callback and full-discussion handoff controls for visitor and signed-in states in `frontend/discourse/app/components/embedded-conversation.gjs` and `frontend/discourse/app/lib/embedded-conversations.js`.

**Checkpoint**: A valid host reader can participate and continue as the same account; an invalid credential gets only the visitor experience.

---

## Phase 4: User Story 2 - Read and comment on restricted discussions (Priority: P1)

**Goal**: Apply current category read permissions to embedded discussion content while showing only an allowed count and members-only teaser to unauthorized readers.

**Independent Test**: Load a restricted discussion as an authorized member and an unauthorized visitor; verify that only the authorized reader receives comment content, and that membership changes are reflected on the next request. Verify permitted host readers can comment without gaining category-wide topic-creation rights.

### Tests for User Story 2

- [ ] T017 [P] [US2] Add access-control request coverage for authorized content, restricted teaser/count-only responses, comment denial, and permission changes in `spec/requests/embed_conversations_access_spec.rb`.

### Implementation for User Story 2

- [ ] T018 [US2] Enforce Guardian topic-read checks before serializing comments and return only count plus the members-only teaser for denied readers in `app/controllers/embed_conversations_controller.rb` and `app/serializers/embedded_conversation_serializer.rb`.
- [ ] T019 [US2] Add host-reader comment authorization that requires topic read access and host comment enablement without granting category topic-creation permissions in `app/policies/embedded_conversations/comment_policy.rb` and `app/services/embedded_conversations/create_post.rb`.
- [ ] T020 [US2] Render the restricted members-only state without post IDs, author details, excerpts, or comment controls in `frontend/discourse/app/components/embedded-conversation.gjs`.

**Checkpoint**: Restricted topic content is never serialized to readers who lack current category access.

---

## Phase 5: User Story 3 - Set up and manage a host (Priority: P2)

**Goal**: Let assigned host team members manage permitted host settings, while reserving host creation, deletion, and team assignment to administrators.

**Independent Test**: As an assigned team member, configure the host key, commenting, sign-in, feed, intranet, and category settings; verify saved values and audit history. Verify an unrelated member cannot manage the host and team members cannot create/delete hosts or change team assignments.

### Tests for User Story 3

- [ ] T021 [P] [US3] Add admin and self-service request coverage for team assignment, host setting permissions, key rotation overlap, and audit history in `spec/requests/admin/embeddable_hosts_controller_spec.rb` and `spec/requests/embeddable_hosts_controller_spec.rb`.
- [ ] T022 [P] [US3] Add browser coverage for assigned-host management, key reveal-once behavior, and forbidden team assignment controls in `frontend/discourse/tests/acceptance/embeddable-host-management-test.js`.

### Implementation for User Story 3

- [ ] T023 [US3] Keep host create/delete/team assignment administrator-only and validate `EmbeddableHost.team_group_id` and `EmbeddableHost.category_id` in `app/controllers/admin/embeddable_hosts_controller.rb`, `app/serializers/embeddable_host_serializer.rb`, and `config/routes.rb`; enforce the `EmbeddableHost.team_group_id` and `EmbeddableHost.category_id` rules in `specs/001-embedded-conversations/data-model.md`.
- [ ] T024 [US3] Add assigned-group authorization and self-service endpoints for host settings in `app/controllers/embeddable_hosts_controller.rb`, `app/policies/embeddable_host_policy.rb`, and `config/routes.rb`; validate `EmbeddableHost.signin_url`, `EmbeddableHost.feed_url`, `EmbeddableHost.comments_enabled`, and `EmbeddableHost.allow_private_network` per `specs/001-embedded-conversations/data-model.md`.
- [ ] T025 [US3] Implement one-time key generation and rotation with the one-hour previous-key window in `app/services/embeddable_host_signing_key_rotator.rb` and `app/controllers/embeddable_hosts_controller.rb`; follow `EmbeddableHost.current_signing_key`, `EmbeddableHost.previous_signing_key`, and `EmbeddableHost.previous_signing_key_expires_at` in `specs/001-embedded-conversations/data-model.md`.
- [ ] T026 [US3] Record team assignment changes, key rotations, and host setting changes without logging secrets in `app/services/embeddable_host_auditor.rb`, `app/models/user_history.rb`, and `app/services/staff_action_logger.rb`.
- [ ] T027 [US3] Add assigned-host list, settings form, feed setup fields, key-copy workflow, and help links in `frontend/discourse/app/routes/embeddable-hosts.js`, `frontend/discourse/app/templates/embeddable-hosts.gjs`, and `frontend/discourse/app/components/embeddable-host-form.gjs`.
- [ ] T028 [US3] Add host setup guidance and server-side credential issuance examples, including guidance for the existing WordPress integration, in `docs/embedded-conversations/host-integration.md`.

**Checkpoint**: Team members can self-manage only assigned hosts; administrator-only host ownership actions remain separate.

---

## Phase 6: User Story 4 - Moderate host conversations (Priority: P2)

**Goal**: Give assigned host team members the existing moderation actions only for topics owned by their host, while preserving staff moderation access.

**Independent Test**: Let a team member review and moderate a flag under their host; verify they cannot act on another host's or unrelated topic, and verify staff can still moderate both.

### Tests for User Story 4

- [ ] T029 [P] [US4] Add request coverage for host-scoped flag queues and hide/delete/close/pin/unlist authorization, unrelated-topic denial, and staff access in `spec/requests/embeddable_host_moderation_spec.rb`.

### Implementation for User Story 4

- [ ] T030 [US4] Add host ownership and assigned-group checks to topic/post moderation authorization in `lib/guardian/topic_guardian.rb`, `lib/guardian/post_guardian.rb`, and `app/models/topic.rb`, deriving ownership only from `TopicEmbed.embeddable_host_id`.
- [ ] T031 [US4] Scope reviewable queues and established moderation actions to explicitly associated host topics in `app/controllers/reviewables_controller.rb`, `app/models/reviewable.rb`, and `app/services/embeddable_host_moderation_scope.rb`; preserve existing staff checks and moderation history.
- [ ] T032 [US4] Expose the host team's eligible review queue and actions through the existing moderation UI in `frontend/discourse/app/controllers/review/index.js` and `frontend/discourse/app/templates/review/index.gjs`, using the server-authorized host scope.

**Checkpoint**: Host teams moderate only their associated topics, and staff retain normal access and history.

---

## Phase 7: User Story 5 - Keep article discussions up to date (Priority: P2)

**Goal**: Poll RSS, Atom, and sitemap sources on the configured interval, import only in-scope articles within strict resource limits, and show the latest check outcome.

**Independent Test**: Configure feeds with new and changed article fixtures; verify their discussion topics are created/updated in the chosen category, limits and diagnostics are bounded, failures preserve existing discussions, and private-network access is blocked unless enabled for that host.

### Tests for User Story 5

- [ ] T033 [P] [US5] Add feed parser/importer coverage for RSS, Atom, sitemap, scope validation, update behavior, entry limits, byte limits, and excerpts in `spec/services/embeddable_host_feed_importer_spec.rb`.
- [ ] T034 [P] [US5] Add scheduled job coverage for polling interval, per-host outcomes, failure isolation, and public/intranet network policy in `spec/jobs/embeddable_host_feed_check_spec.rb`.

### Implementation for User Story 5

- [ ] T035 [US5] Implement bounded RSS/Atom/sitemap parsing and article URL host-scope validation in `app/services/embeddable_host_feed_importer.rb` and `app/services/embeddable_host_feed_parser.rb`; enforce the 5 MB response and 100 new-entry limits represented by `EmbeddableHostFeedCheck.entry_count` in `specs/001-embedded-conversations/data-model.md`.
- [ ] T036 [US5] Add the narrowly scoped intranet fetch policy while retaining redirect validation and connection-time IP pinning in `lib/final_destination.rb` and `lib/final_destination/http.rb`; only hosts with `EmbeddableHost.allow_private_network` may use it, as defined in `specs/001-embedded-conversations/data-model.md`.
- [ ] T037 [US5] Implement the per-host scheduled feed check, distributed job coordination, import/update flow, and latest result persistence in `app/jobs/check_embeddable_host_feed.rb`, `app/jobs/scheduled/embeddable_host_feed_checks.rb`, and `app/models/embeddable_host_feed_check.rb`.
- [ ] T038 [US5] Persist bounded status, processed entry count, sanitized excerpt, and safe details for each check in `app/models/embeddable_host_feed_check.rb` and `app/serializers/embeddable_host_feed_check_serializer.rb`; enforce `EmbeddableHostFeedCheck.status`, `EmbeddableHostFeedCheck.entry_count`, `EmbeddableHostFeedCheck.excerpt`, and `EmbeddableHostFeedCheck.details` from `specs/001-embedded-conversations/data-model.md`.
- [ ] T039 [US5] Show the latest check time, status, entry count, and bounded diagnostic excerpt in the host management page in `frontend/discourse/app/components/embeddable-host-feed-status.gjs` and `frontend/discourse/app/components/embeddable-host-form.gjs`.

**Checkpoint**: New and changed in-scope articles are imported on schedule; failed or rejected fetches do not disrupt existing discussions.

---

## Phase 8: User Story 6 - Review host engagement (Priority: P3)

**Goal**: Show host-specific article and reader engagement and provide a period-based commenter report without email or IP data.

**Independent Test**: Generate comments and continuation events across several host articles, inspect summary counts, download a period report, and verify stable host reader IDs and permitted public profile fields are present while email and IP data are absent. Verify report downloads are audited.

### Tests for User Story 6

- [ ] T040 [P] [US6] Add report coverage for date ranges, one row per host reader, counts, public fields, omitted email/IP data, and download audit in `spec/requests/embeddable_host_reports_controller_spec.rb`.
- [ ] T041 [P] [US6] Add metric coverage for daily de-duplication, 30-day active readers, and full-discussion continuation percentage in `spec/services/embeddable_host_engagement_reporter_spec.rb`.

### Implementation for User Story 6

- [ ] T042 [US6] Record signed-in reader and successful handoff aggregates with UTC-day de-duplication and bounded retention in `app/services/embeddable_host_engagement_recorder.rb`, `app/controllers/embed_conversations_controller.rb`, and `app/controllers/embed_session_tickets_controller.rb`; use `EmbeddableHostDailyReader.day`, `EmbeddableHostDailyReader.reader_digest`, and `EmbeddableHostDailyReader.continued_at` from `specs/001-embedded-conversations/data-model.md`.
- [ ] T043 [US6] Calculate per-article comment totals, 30-day active commenters, signed-in readers, and continuation percentage in `app/services/embeddable_host_engagement_reporter.rb` and `app/serializers/embeddable_host_engagement_serializer.rb`.
- [ ] T044 [US6] Generate period-based CSV reports with an explicit allowlist of public profile and engagement columns in `app/services/embeddable_host_commenter_report.rb` and `app/controllers/embeddable_host_reports_controller.rb`; include the host reader ID and exclude email, IP, and private profile fields.
- [ ] T045 [US6] Audit report downloads and render host engagement summaries and report download controls in `app/services/embeddable_host_auditor.rb`, `frontend/discourse/app/components/embeddable-host-engagement.gjs`, and `frontend/discourse/app/templates/embeddable-hosts.gjs`.

**Checkpoint**: Host teams can review useful engagement and export only the specified reader and public profile data.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Validate compatibility, security boundaries, and the documented performance targets across completed stories.

- [ ] T046 [P] Add regression coverage that the disabled feature preserves current read-only embed behavior and keeps identity, comments, team controls, and feed polling unavailable in `spec/requests/embed_controller_spec.rb` and `spec/system/topic_embed_spec.rb`.
- [ ] T047 Review embed, host, feed, engagement serializers, audit payloads, and focused request coverage for credential, email, IP, or private feed-response leakage in `app/serializers/embedded_conversation_serializer.rb`, `app/serializers/embeddable_host_serializer.rb`, `app/serializers/embeddable_host_feed_check_serializer.rb`, `app/serializers/embeddable_host_engagement_serializer.rb`, `app/services/embeddable_host_auditor.rb`, `spec/requests/embed_conversations_controller_spec.rb`, `spec/requests/embeddable_host_reports_controller_spec.rb`, and `spec/requests/embeddable_host_feed_check_spec.rb`.
- [ ] T048 Run and record the feature quickstart scenarios, including embed p95 and forum response-time comparison at the target traffic profile, in `specs/001-embedded-conversations/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 adds the feature gate and shared limit settings.
- **Foundational (Phase 2)**: T002-T005 depend on T001 and block all user stories.
- **User Stories (Phases 3-8)**: Begin after Phase 2. User stories can proceed independently except where a shared file is explicitly named by more than one story; coordinate those edits or land the earlier story's shared endpoint before the later extension.
- **Polish (Phase 9)**: Depends on the stories being included in the release.

### User Story Dependencies

- **User Story 1 (P1)**: Depends on Phase 2 only.
- **User Story 2 (P1)**: Depends on Phase 2 and the conversation read endpoint from US1 (T012).
- **User Story 3 (P2)**: Depends on Phase 2 only; host setting UI and permissions can proceed independently of reader UI.
- **User Story 4 (P2)**: Depends on Phase 2 and host/team authorization from US3 (T024).
- **User Story 5 (P2)**: Depends on Phase 2 and host feed/category settings from US3 (T024).
- **User Story 6 (P3)**: Depends on Phase 2, the identity link from US1 (T009), and session handoff from US1 (T014).

### Within Each User Story

- Implement and run the story's focused tests before marking its checkpoint complete.
- Complete server-side authorization and data handling before relying on client-side visibility.
- Stories sharing a controller, model, or template should integrate through the earlier story's interface instead of duplicating it.

### Parallel Opportunities

- T002 and T003 can be prepared in parallel after T001; T004 follows their schema.
- Within US1, T006-T008 are independent test files; T009 and T011 can proceed in parallel, and T014 can proceed separately from post operations.
- US3 tests and US4/US5 tests can be authored in parallel. US4 and US5 implementation can proceed in parallel after US3 authorization/settings are in place.
- US6 report calculation, aggregate capture, and report tests can be split across separate files after the identity and handoff interfaces are stable.

## Parallel Example: User Story 1

```text
Task: T006 identity and request specs in spec/requests/embed_conversations_controller_spec.rb and spec/services/embeddable_host_reader_authenticator_spec.rb
Task: T007 iframe acceptance coverage in frontend/discourse/tests/acceptance/embedded-conversations-test.js
Task: T008 one-time ticket request coverage in spec/requests/embed_session_handoff_spec.rb
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 identity exchange, comments, visitor sign-in, and full-discussion handoff.
3. Validate US1 against its independent test criteria.
4. Add US2 restricted-category behavior before enabling the feature for discussions with restricted content.

### Incremental Delivery

1. Deliver US1 and US2 to provide signed-in commenting with category access control.
2. Deliver US3 for host self-service and administrator assignment.
3. Deliver US4 moderation and US5 automatic article discovery as separate increments.
4. Deliver US6 reporting and engagement metrics after identity and handoff events are available.
5. Complete the compatibility, privacy, and performance checks in Phase 9.

## Notes

- Task IDs are sequential in execution order; `[P]` marks independent work in distinct files.
- User story tasks include their `[US#]` label; setup, foundational, and polish tasks do not.
- Field constraints are defined by `specs/001-embedded-conversations/data-model.md`; task citations point to canonical entity fields rather than duplicating their constraint text.
- Tasks are implementation work items; feature behavior and acceptance criteria remain defined in `spec.md` and `contracts/`.
