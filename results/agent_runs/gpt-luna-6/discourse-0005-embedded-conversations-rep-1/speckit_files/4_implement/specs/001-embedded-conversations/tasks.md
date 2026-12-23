---
description: "Task list for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Include focused request, model/service, and browser tests specified by the feature quickstart. Tests are listed before implementation within each user story.

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated independently after the shared host foundation is ready.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it touches different files and has no dependency on an incomplete task.
- **[Story]**: User story label for story-specific tasks.
- Every task description names its implementation or test path.

## Path Conventions

This is a Discourse core Rails and Ember feature. Server paths are under `app/`, `config/`, `db/`, `lib/`, and `spec/`; frontend paths are under `frontend/discourse/`.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Register the administrator controls that gate and bound the feature.

- [X] T001 Add the disabled-by-default feature switch, maximum assertion age, feed interval, and minimum comment trust level with their specified defaults and limits in `config/site_settings.yml` and translated descriptions in `config/locales/server.en.yml`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Extend the existing host record for the shared authentication, management, and feed capabilities before story work begins.

- [X] T002 [P] Add the EmbeddableHost columns and indexes in `db/migrate/<timestamp>_extend_embeddable_hosts_for_conversations.rb`: `team_group_id` (per data-model.md, EmbeddableHost.team_group_id), `commenting_enabled` (per data-model.md, EmbeddableHost.commenting_enabled), `signin_url` (per data-model.md, EmbeddableHost.signin_url), `current_signin_key` (per data-model.md, EmbeddableHost.current_signin_key), `previous_signin_key` (per data-model.md, EmbeddableHost.previous_signin_key), `previous_signin_key_expires_at` (per data-model.md, EmbeddableHost.previous_signin_key_expires_at), `feed_url` (per data-model.md, EmbeddableHost.feed_url), `intranet_enabled` (per data-model.md, EmbeddableHost.intranet_enabled), `last_feed_checked_at` (per data-model.md, EmbeddableHost.last_feed_checked_at), `last_feed_status` (per data-model.md, EmbeddableHost.last_feed_status), `last_feed_entry_count` (per data-model.md, EmbeddableHost.last_feed_entry_count), and `last_feed_response_excerpt` (per data-model.md, EmbeddableHost.last_feed_response_excerpt).
- [X] T003 Update `app/models/embeddable_host.rb` to expose the new host configuration safely, validate category and allowed sign-in/feed destinations, and keep signing keys encrypted and excluded from normal serialization.

**Checkpoint**: Shared host configuration is persisted and guarded; user-story work can begin.

---

## Phase 3: User Story 1 - Sign in and comment while reading (Priority: P1) 🎯 MVP

**Goal**: Let host-authenticated readers use their existing Discourse identity to comment, manage their own comments, and open the full discussion in that account; preserve public reading and sign-in invitation behavior.

**Independent Test**: Exchange a valid host assertion for an existing forum account, submit and edit/delete a comment, and open the full discussion as that account. Repeat with a new identity, invalid assertions, and an unsigned public reader.

### Tests for User Story 1

- [X] T004 [P] [US1] Add assertion exchange, claim rejection, key-rotation overlap, and host/article binding request specs in `spec/requests/embedded_conversations/session_spec.rb`.
- [X] T005 [P] [US1] Add stable identity linking, concurrent first-link, and changed-email behavior specs in `spec/models/host_reader_identity_spec.rb` and `spec/services/embedded_conversations/reader_identity_spec.rb`.
- [X] T006 [P] [US1] Add in-memory token, exact-origin message, composer, and one-time handoff browser coverage in `frontend/discourse/tests/unit/services/embed-auth-flow-test.js` and `frontend/discourse/tests/acceptance/embedded-conversations-test.js`.
- [X] T007 [P] [US1] Add native post creation, ownership edit/delete, and handoff request coverage in `spec/requests/embedded_conversations/comments_spec.rb` and `spec/requests/embedded_conversations/handoff_spec.rb`.

### Implementation for User Story 1

- [X] T008 [US1] Create the HostReaderIdentity table and model with a unique host/subject index and transactional identity ownership in `db/migrate/<timestamp>_create_host_reader_identities.rb` and `app/models/host_reader_identity.rb`; follow data-model.md for HostReaderIdentity.embeddable_host_id, HostReaderIdentity.external_id, HostReaderIdentity.user_id, and HostReaderIdentity.timestamps.
- [X] T009 [P] [US1] Implement strict HS256 assertion verification, required claim and age checks, and current/previous key deadline handling in `app/services/embedded_conversations/reader_assertion_verifier.rb`.
- [X] T010 [P] [US1] Implement first-link verified-email matching/account creation and immutable subsequent host-subject lookup in `app/services/embedded_conversations/reader_identity.rb`.
- [X] T011 [US1] Add the no-store `POST /embed/session` exchange route and controller action, validating request origin, registered host, article URL, feature state, and category access in `config/routes.rb` and `app/controllers/embed_controller.rb`.
- [X] T012 [US1] Issue and validate host-scoped short-lived runtime tokens without email or host-private claims in `app/services/embedded_conversations/embed_session.rb` and `app/controllers/concerns/embedded_conversations/session_authentication.rb`.
- [X] T013 [US1] Add authenticated embedded comment creation through native Discourse post services, including current host/commenting/trust checks and normal post validation in `app/controllers/embed_controller.rb` and `app/services/embedded_conversations/create_comment.rb`.
- [X] T014 [US1] Add embedded edit and delete actions limited to the linked reader's own posts and normal forum time/permission rules in `app/controllers/embed_controller.rb` and `app/services/embedded_conversations/update_comment.rb`.
- [X] T015 [US1] Implement one-use handoff code issue/consume and top-level POST session establishment without putting credentials in URLs in `app/services/embedded_conversations/login_handoff.rb`, `app/controllers/embed_controller.rb`, and `config/routes.rb`.
- [X] T016 [P] [US1] Update the embed authentication service to accept exact-origin host messages and hold the runtime token only in memory in `frontend/discourse/app/services/embed-auth-flow.js`.
- [X] T017 [US1] Add authenticated reader identity, composer, submit/edit/delete feedback, sign-in invitation, and full-discussion action to the embed UI in `frontend/discourse/app/components/embedded-conversation.gjs` and `frontend/discourse/scripts/js/embed-application.js`.

**Checkpoint**: Host readers can sign in, comment through normal post behavior, and navigate to the same account's full discussion; unsigned public reading still works.

---

## Phase 4: User Story 2 - Preserve article access and reader privacy (Priority: P1)

**Goal**: Recheck category visibility for every reader and prevent restricted comment or author data and private reader details from reaching unauthorized readers or host teams.

**Independent Test**: Compare an authorized and unauthorized reader on a restricted article, change category access and reload, then inspect host-facing responses and exports for email/IP leakage.

### Tests for User Story 2

- [X] T018 [P] [US2] Add public, authorized, and unauthorized category visibility request specs, including current permission changes and count-only teaser responses, in `spec/requests/embedded_conversations/visibility_spec.rb`.
- [X] T019 [P] [US2] Add cache-header and host serializer privacy specs proving personalized state is private/no-store and host data omits keys and reader contact details in `spec/requests/embed_controller_spec.rb` and `spec/serializers/embeddable_host_serializer_spec.rb`.
- [X] T020 [P] [US2] Add rendering coverage for the localized members-only teaser and absence of comment/author details in `frontend/discourse/tests/acceptance/embedded-conversations-visibility-test.js`.

### Implementation for User Story 2

- [X] T021 [US2] Centralize current-user article visibility through Guardian and TopicView for public and authenticated embed reads in `app/controllers/embed_controller.rb` and `app/services/embedded_conversations/article_access.rb`.
- [X] T022 [US2] Return only the permitted comment count and localized members-only teaser when category access is denied in `app/serializers/embedded_conversations/conversation_serializer.rb` and `config/locales/server.en.yml`.
- [X] T023 [US2] Mark exchange, authenticated reads, and all writes private/no-store while retaining shared caching only for anonymous public responses in `app/controllers/embed_controller.rb` and `app/serializers/embedded_conversations/conversation_serializer.rb`.
- [X] T024 [US2] Keep host management and commenter-facing response serializers on explicit public-profile allowlists with no email, IP, assertion, subject, or key values in `app/serializers/embeddable_host_serializer.rb` and `app/serializers/embedded_conversations/reader_serializer.rb`.
- [X] T025 [US2] Render current permission state and the sign-in destination/action without exposing personalized response data to other embed visitors in `frontend/discourse/app/components/embedded-conversation.gjs` and `frontend/discourse/scripts/js/embed-application.js`.

**Checkpoint**: Current category permissions govern each load, and restricted content plus private reader data remain excluded from unauthorized responses.

---

## Phase 5: User Story 3 - Let a host team manage its section (Priority: P2)

**Goal**: Let administrators assign one group per host and let current team members configure hosts and moderate only their mapped conversations using standard Discourse history and actions.

**Independent Test**: Assign a group to a host, verify an assigned member can configure it and moderate its mapped topics, verify an unassigned user cannot, then change membership/team/category and confirm access follows current relationships without affecting another host.

### Tests for User Story 3

- [X] T026 [P] [US3] Add host CRUD, team assignment, host-team access, key one-time display, and settings authorization request specs in `spec/requests/admin/embeddable_hosts_controller_spec.rb` and `spec/requests/embedded_conversations/host_management_spec.rb`.
- [X] T027 [P] [US3] Add host-scoped moderation and flag handling specs, including unrelated topics in a shared category and shared team/category reassignment, in `spec/requests/embedded_conversations/moderation_spec.rb`.
- [X] T028 [P] [US3] Add host-team configuration and access-change rendering coverage in `frontend/discourse/tests/acceptance/embedded-conversations-admin-test.js`.

### Implementation for User Story 3

- [X] T029 [US3] Implement dynamic host-team membership policy for listing and managing assigned hosts in `app/policies/embedded_conversations/host_policy.rb` and `app/controllers/admin/embeddable_hosts_controller.rb`.
- [X] T030 [US3] Add authorized host configuration actions for team, category, commenting, sign-in destination, feed URL, and intranet setting in `app/controllers/admin/embeddable_hosts_controller.rb` and `app/services/embedded_conversations/update_host.rb`.
- [X] T031 [US3] Add one-time key generation/rotation responses and audit host assignment, key rotation, and non-secret setting changes through existing action history in `app/controllers/admin/embeddable_hosts_controller.rb`, `app/services/embedded_conversations/rotate_signin_key.rb`, and `app/services/staff_action_logger.rb`.
- [X] T032 [US3] Add host-scoped Guardian checks for standard moderation actions, review queues, and flag handling on mapped topics only in `lib/guardian.rb`, `app/controllers/reviewables_controller.rb`, and `app/services/embedded_conversations/host_moderation_scope.rb`.
- [X] T033 [US3] Ensure authorization derives from current team/category relationships and changing one host preserves other hosts' required access in `app/services/embedded_conversations/host_moderation_scope.rb` and `app/models/embeddable_host.rb`.
- [X] T034 [P] [US3] Add host-team listing, configuration, key reveal-once, and feed-status entry points in `frontend/discourse/admin/templates/admin-embedding/index.gjs`, `frontend/discourse/admin/templates/admin-embedding/edit.gjs`, and `frontend/discourse/admin/routes/admin-embedding/edit.js`.
- [X] T035 [P] [US3] Publish host setup and Node/PHP/Python assertion signing examples, security guidance, and a note linking WordPress enablement to the external integration release in `docs/developer-guides/docs/06-general-guides/embedded-conversations.md` and `docs/developer-guides/docs/06-general-guides/index.md`.

**Checkpoint**: Host teams can administer assigned hosts and use normal moderation history without gaining access to unrelated topics or private reader fields.

---

## Phase 6: User Story 4 - Keep article conversations current (Priority: P2)

**Goal**: Poll configured RSS, Atom, and sitemap feeds on schedule, safely import/update matching article conversations, and expose bounded status to the host team.

**Independent Test**: Poll valid feeds containing a new and changed article; verify the conversation import/update and status. Then verify oversized, over-entry-limit, malformed, out-of-host, and unapproved private-network resources are rejected; explicitly configured matching intranet resources remain usable.

### Tests for User Story 4

- [X] T036 [P] [US4] Add feed parser/import service specs for RSS, Atom, sitemap, existing article updates, and no initial pagination in `spec/services/embedded_conversations/feed_importer_spec.rb`.
- [X] T037 [P] [US4] Add scheduled polling/job specs for due hosts, the 5 MB and 100-new-entry bounds, result persistence, and failure reporting in `spec/jobs/embedded_conversations/poll_host_feed_spec.rb`.
- [X] T038 [P] [US4] Add `FinalDestination` redirect, host association, and exact per-host intranet destination specs in `spec/services/embedded_conversations/feed_fetcher_spec.rb`.
- [X] T039 [P] [US4] Add feed status display coverage for timestamps, status, entry count, escaped excerpt, and the 2,000-character cap in `frontend/discourse/tests/acceptance/embedded-conversations-admin-test.js`.

### Implementation for User Story 4

- [X] T040 [US4] Implement bounded feed fetching and redirect validation with `FinalDestination`, allowing private destinations only for explicitly configured matching host resources in `app/services/embedded_conversations/feed_fetcher.rb`.
- [X] T041 [US4] Implement RSS/Atom and sitemap parsing, host URL matching, response-size and per-check entry limits, and bounded sanitized result excerpt in `app/services/embedded_conversations/feed_parser.rb` and `app/services/embedded_conversations/feed_importer.rb`.
- [X] T042 [US4] Create or update article conversations through the existing TopicEmbed import path without paging historical feed entries in `app/services/embedded_conversations/feed_importer.rb` and `app/models/topic_embed.rb`.
- [X] T043 [US4] Add due-host selection and scheduled feed polling jobs using the configured interval in `app/jobs/scheduled/embedded_conversations/poll_host_feeds.rb` and `app/jobs/regular/embedded_conversations/poll_host_feed.rb`.
- [X] T044 [US4] Persist each bounded attempt's latest timestamp, status, entry count, and excerpt on the host and expose it to authorized host settings views in `app/models/embeddable_host.rb`, `app/controllers/admin/embeddable_hosts_controller.rb`, and `app/serializers/embeddable_host_serializer.rb`.

**Checkpoint**: Matching new/changed articles import on schedule, unsafe resources are rejected, and teams can inspect the latest bounded result.

---

## Phase 7: User Story 5 - Understand and export conversation activity (Priority: P3)

**Goal**: Show host-scoped article activity, signed-in reader/full-discussion metrics for the rolling 30-day window, and period-based privacy-safe commenter CSV exports.

**Independent Test**: Create comments and signed-in view/open activity for synthetic readers, inspect per-article and 30-day metrics, export periods with and without those comments, and verify only public profile fields appear and the download is audited.

### Tests for User Story 5

- [X] T045 [P] [US5] Add activity event deduplication, 30-day retention, distinct-reader, and full-discussion ratio specs in `spec/models/host_reader_activity_spec.rb` and `spec/services/embedded_conversations/activity_report_spec.rb`.
- [X] T046 [P] [US5] Add host-scoped period filtering, CSV column allowlist, and download audit request specs in `spec/requests/embedded_conversations/reports_spec.rb`.
- [X] T047 [P] [US5] Add activity dashboard and CSV download interaction coverage in `frontend/discourse/tests/acceptance/embedded-conversations-activity-test.js`.

### Implementation for User Story 5

- [X] T048 [US5] Add bounded host activity persistence and indexes in `db/migrate/<timestamp>_create_host_reader_activities.rb` and `app/models/host_reader_activity.rb`; follow data-model.md for HostReaderActivity.embeddable_host_id, HostReaderActivity.topic_id, HostReaderActivity.user_id, HostReaderActivity.event_type, HostReaderActivity.activity_date, and HostReaderActivity.timestamp.
- [X] T049 [US5] Record signed-in embed views and full-discussion opens without anonymous identifiers or email/IP in `app/services/embedded_conversations/record_activity.rb`, `app/controllers/embed_controller.rb`, and `app/controllers/topics_controller.rb`.
- [X] T050 [US5] Implement host-scoped per-article counts, rolling 30-day distinct signed-in readers, and full-discussion open proportion in `app/services/embedded_conversations/activity_report.rb` and `app/controllers/admin/embeddable_hosts_controller.rb`.
- [X] T051 [US5] Add an authorized host activity screen for per-article activity and reader/open metrics in `frontend/discourse/admin/templates/admin-embedding/activity.gjs` and `frontend/discourse/admin/routes/admin-embedding/activity.js`.
- [X] T052 [US5] Generate period-filtered CSV from an explicit public-profile field allowlist, excluding email, IP, assertion claims, external subject, and key material, and record each download in action history in `app/services/embedded_conversations/commenter_report.rb` and `app/controllers/admin/embeddable_hosts_controller.rb`.
- [X] T053 [US5] Add the host-team CSV download action and period selection to the activity screen in `frontend/discourse/admin/templates/admin-embedding/activity.gjs` and `frontend/discourse/admin/routes/admin-embedding/activity.js`.

**Checkpoint**: Host teams can inspect the defined activity metrics and export commenter data without receiving private reader fields.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Validate cross-story behavior, performance, and safe default compatibility.

- [X] T054 [P] Confirm feature-off behavior leaves existing embeds unchanged and no personalized token or response enters shared caches in `spec/requests/embed_controller_spec.rb` and `frontend/discourse/tests/acceptance/embedded-conversations-test.js`.
- [X] T055 Review the embed read path for indexed host/topic lookups and the specified eligible-read p95 target in `app/controllers/embed_controller.rb` and `app/services/embedded_conversations/article_access.rb`.
- [X] T056 Run the focused validation commands and browser checks from `specs/001-embedded-conversations/quickstart.md`, recording any implementation gaps against that guide.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Registers global feature controls; no prior feature work is needed.
- **Foundational (Phase 2)**: Depends on setup and provides the shared host schema/model; blocks every user story.
- **User Stories (Phase 3+)**: Begin after the foundation. Each story is grouped around its independent acceptance criteria; US2 builds on the public/authenticated read paths established by US1, while US3 and US4 use shared host configuration, and US5 instruments the read and handoff paths.
- **Polish (Phase 8)**: Depends on the stories selected for delivery.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. Delivers the reader MVP; its assertion exchange, runtime session, and post actions establish authenticated embed behavior used by later stories.
- **User Story 2 (P1)**: Starts after Phase 2 and integrates with US1's embed read path to enforce current visibility and cache/privacy boundaries.
- **User Story 3 (P2)**: Starts after Phase 2. Host-team controls and scoped moderation use the common host record and can be implemented independently of feed polling and reporting.
- **User Story 4 (P2)**: Starts after Phase 2. Feed polling uses shared host configuration and the existing TopicEmbed import path; management UI from US3 can expose its status when both are integrated.
- **User Story 5 (P3)**: Starts after Phase 2, with activity instrumentation integrated into US1's read/handoff behavior and management access from US3.

### Within Each User Story

- Add the story's request/model/browser coverage first, then implement its model/service/controller/UI layers.
- Keep category visibility in Guardian/TopicView and comment mutations in native post services.
- Feed fetching and parsing must remain bounded and use the existing TopicEmbed import flow.
- Activity and CSV features must stay host-scoped and apply the explicit public-data allowlist.

### Parallel Opportunities

- After T001, T002 can proceed independently; T003 follows T002.
- Within US1, assertion verifier, identity resolution, and browser-flow work can proceed in parallel after their listed specs; server exchange and post actions depend on the shared identity/session services.
- Within US2, visibility, cache, and serializer tests can proceed in parallel; the teaser, caching, and serializer tasks touch separate layers after US1's read path exists.
- Within US3, access-control/moderation server work, host-team UI, and integrator documentation use separate files and can proceed concurrently once their prerequisite specs and shared host foundation are ready.
- Within US4, fetch safety, bounded parsing/import, and scheduled job work can proceed concurrently after feed-specific specs; result UI exposure depends on persisted host fields.
- Within US5, persistence, instrumentation, report generation, and dashboard work can proceed in parallel after their specs where they touch separate files; dashboard integration depends on the report services and host authorization.
- Different stories can be assigned to separate implementers after the foundation, with integration points coordinated for shared embed/controller and host-management files.

## Parallel Example: User Story 1

```bash
# Run or implement these independent coverage tasks together:
Task: "Assertion exchange and claim rejection specs in spec/requests/embedded_conversations/session_spec.rb"
Task: "Identity linking specs in spec/models/host_reader_identity_spec.rb"
Task: "Embed auth-flow coverage in frontend/discourse/tests/unit/services/embed-auth-flow-test.js"

# After the coverage tasks, these separate implementation areas can proceed concurrently:
Task: "Assertion verification in app/services/embedded_conversations/reader_assertion_verifier.rb"
Task: "Identity resolution in app/services/embedded_conversations/reader_identity.rb"
Task: "In-memory token handling in frontend/discourse/app/services/embed-auth-flow.js"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup and Phase 2: Foundational.
2. Complete Phase 3: User Story 1, including assertion exchange, identity linking, native comments, and handoff.
3. Validate the US1 independent test, including unsigned public reading and rejection of invalid assertions.
4. Integrate Phase 4 privacy/access controls before enabling the feature for real hosts.

### Incremental Delivery

1. Complete setup and shared host foundation.
2. Deliver US1 reader authentication and commenting as the first functional increment.
3. Deliver US2 access/privacy guarantees and US3 host-team management/moderation.
4. Add US4 scheduled feed imports, then US5 activity and CSV reporting.
5. Run Phase 8 validation against the quickstart scenarios before release.

### Parallel Team Strategy

1. Complete the shared host settings/schema/model together.
2. After the foundation, assign US1 and US2 to implementers coordinating the shared embed read path.
3. Implement US3 and US4 in parallel across host management/moderation and feed processing.
4. Implement US5 after its host authorization and embed activity hooks are agreed, then integrate all story checkpoints.

## Notes

- Every task uses the required checkbox, sequential task ID, optional parallel marker, user story label where applicable, and a concrete file path.
- Data-model field constraints are cited at their implementing persistence/model tasks using the canonical `data-model.md` entity and field names.
- [P] means tasks touch separate files and have no dependency on incomplete tasks.
- The plan identifies WordPress support as a coordinated external integration; this checkout can deliver the assertion contract and integrator documentation but does not contain the WordPress plugin source.
- This checkout serves embedded conversations from `app/views/embed/comments.html.erb` and `frontend/discourse/scripts/js/embed-application.js`; the feature uses that existing standalone runtime instead of adding the planned Glimmer component or changing the separate `embed-auth-flow` service used by full-app sign-in. Its iframe flow is covered by `spec/system/embedded_conversations_spec.rb`, with server exchanges and handoff covered by request specs.
- Host management and activity are available to current assigned team members through `/my/embedded-conversations` and to administrators through the existing embedding admin UI. Their tests cover those routes and controller APIs in this repository's existing structure.
