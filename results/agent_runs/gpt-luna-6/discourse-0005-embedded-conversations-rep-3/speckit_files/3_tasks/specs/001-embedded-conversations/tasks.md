---

description: "Implementation tasks for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/embedded-conversations.md](contracts/embedded-conversations.md), [quickstart.md](quickstart.md)

**Tests**: Include automated coverage because [quickstart.md](quickstart.md) explicitly calls for feature request, service, job, and embed-interface tests.

**Organization**: Tasks are grouped by the five user stories. Backend and frontend test tasks are placed before the implementation tasks for their story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it touches separate files and has no dependency on an incomplete task.
- **[Story]**: User story served by the task (US1–US5).
- Every task description names the file or directory to change.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the global controls needed to roll out and configure the feature.

- [ ] T001 Add the default-off feature gate and administrator limits in `config/site_settings.yml`, following [data-model.md](data-model.md): `SiteSettings.embedded_conversations_enabled`, `SiteSettings.embedded_conversations_max_reader_credential_lifetime_hours`, `SiteSettings.embedded_conversations_feed_polling_interval_minutes`, and `SiteSettings.embedded_conversations_min_trust_level`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Create shared identity and embed integration seams required by the user stories.

- [ ] T002 Add the shared host-reader and article-ownership columns and indexes in `db/migrate/<timestamp>_add_embedded_conversation_identity.rb`, following [data-model.md](data-model.md): `EmbeddableHost.reader_public_key`, `EmbeddableHost.previous_reader_public_key`, `EmbeddableHost.previous_reader_key_valid_until`, `EmbeddableHostReader.embeddable_host_id`, `EmbeddableHostReader.external_id`, `EmbeddableHostReader.user_id`, `EmbeddableHostReader.first_continued_at`, and `TopicEmbed.embeddable_host_id`.
- [ ] T003 Add the `EmbeddableHostReader` model and associations in `app/models/embeddable_host_reader.rb`, `app/models/embeddable_host.rb`, and `app/models/topic_embed.rb`; enforce the host-scoped uniqueness and account-link invariants for `EmbeddableHostReader.embeddable_host_id`, `EmbeddableHostReader.external_id`, and `EmbeddableHostReader.user_id` from [data-model.md](data-model.md).
- [ ] T004 Add feature-gated dispatch points and session-aware embed routes in `app/controllers/embed_controller.rb` and `config/routes.rb`, preserving the existing embed response behavior when `SiteSettings.embedded_conversations_enabled` is false.

**Checkpoint**: Shared settings, persistence, and embed dispatch seams are ready for story work.

---

## Phase 3: User Story 1 - Read and comment as a host reader (Priority: P1) 🎯 MVP

**Goal**: Recognize host readers, let them comment under their forum identity, and let them continue to the same discussion without leaving the embed.

**Independent Test**: Use a valid host assertion for a linked account and a first-time account; verify identity, comment submission, immediate author visibility, sign-in handoff for visitors, and same-account continuation to the full discussion.

### Tests for User Story 1

- [ ] T005 [P] [US1] Add request and service coverage for signed credential validation, account linking/creation, session exchange, key transition, continuation replay protection, and comment authorization in `spec/requests/embedded_conversations/host_sessions_controller_spec.rb` and `spec/services/embedded_conversations/host_reader_linker_spec.rb`.
- [ ] T006 [P] [US1] Add embed handshake, comment composer, immediate post display, and sign-in handoff coverage in `frontend/discourse/tests/acceptance/embedded-conversations-test.js`.

### Implementation for User Story 1

- [ ] T007 [US1] Implement RS256 assertion verification and host-reader resolution/account linking in `app/services/embedded_conversations/verify_reader_credential.rb` and `app/services/embedded_conversations/link_host_reader.rb`; use verified email transiently, update optional profile details, and cite [data-model.md](data-model.md) `EmbeddableHostReader.embeddable_host_id`, `EmbeddableHostReader.external_id`, and `EmbeddableHostReader.user_id`.
- [ ] T008 [US1] Implement short-lived embed-token issue and resolution in `app/services/embedded_conversations/reader_session.rb` using only `EmbeddedReaderSession.audience`, `EmbeddedReaderSession.host_id`, `EmbeddedReaderSession.host_reader_id`, `EmbeddedReaderSession.iat`, and `EmbeddedReaderSession.exp` as specified in [data-model.md](data-model.md); resolve the forum user through the mapping and omit email, IP, and forum account ID from the token.
- [ ] T009 [US1] Implement credential exchange and one-time top-level continuation endpoints in `app/controllers/embed/host_sessions_controller.rb`, `app/controllers/embed/continuations_controller.rb`, and `config/routes.rb`; store continuation-code digests in Redis with a short TTL and atomically consume each code once.
- [ ] T010 [US1] Implement eligible article comment creation through the normal post-creation path in `app/services/embedded_conversations/create_comment.rb`, retaining trust, length, rate, spam, watched-word, and review protections while allowing host authorization without category topic-creation permission.
- [ ] T011 [US1] Extend embed reader authentication, flat ordered comments, comment edit/delete states, and the host sign-in/full-discussion actions in `frontend/discourse/app/services/embed-auth-flow.js`, `frontend/discourse/app/components/embed-mode-composer.gjs`, `frontend/discourse/app/components/embed-topic-footer.gjs`, and `frontend/discourse/scripts/js/embed-application.js`; send the session token in authorization headers without relying on third-party cookies.
- [ ] T012 [US1] Add the host-side credential issuance, origin-checked `postMessage` handoff, and API setup guide in `docs/embedded-conversations.md`, matching the claims and endpoint behavior in `contracts/embedded-conversations.md`.

**Checkpoint**: A host reader can authenticate, comment, and continue to the full discussion independently of later team, moderation, and feed work.

---

## Phase 4: User Story 2 - Keep restricted conversations private (Priority: P1)

**Goal**: Apply current category read access to embedded comments and return only the permitted count and notice to unauthorized readers.

**Independent Test**: Compare authorized and unauthorized views of a restricted article, verify the unauthorized representation contains no comment body or author identity, then change membership and reload to confirm access updates.

### Tests for User Story 2

- [ ] T013 [P] [US2] Add request coverage for authorized comments, restricted count/notice responses, membership changes, and authorization-safe caching in `spec/requests/embedded_conversations/restricted_comments_spec.rb`.

### Implementation for User Story 2

- [ ] T014 [US2] Implement per-request category visibility and restricted response shaping in `app/services/embedded_conversations/read_comments.rb` and `app/serializers/embedded_comments_serializer.rb`; return only `restricted`, `reply_count`, and `members_only` notice for unauthorized readers, and omit all post and author fields.
- [ ] T015 [US2] Integrate the read service with embed dispatch in `app/controllers/embed_controller.rb` and ensure authenticated response caching varies safely by authorization identity and permission state or is bypassed.

**Checkpoint**: Category access changes take effect on the next request, with no restricted comment content or identities in unauthorized responses.

---

## Phase 5: User Story 3 - Manage a host without forum administrator help (Priority: P2)

**Goal**: Let administrators assign host teams and let team members manage host sign-in, commenting, feeds, intranet status, categories, and reader keys.

**Independent Test**: Assign an ordinary group to a host, configure each host setting as a group member, verify non-members are denied, verify category eligibility, and confirm a rotated key is shown once while the previous key remains valid for one hour.

### Tests for User Story 3

- [ ] T016 [P] [US3] Add request coverage for team assignment, host-scoped authorization, category eligibility, key generation/rotation, and one-time private-key disclosure in `spec/requests/admin/embeddable_hosts_controller_spec.rb`.
- [ ] T017 [P] [US3] Add admin interface coverage for host team settings and key rotation in `spec/system/admin_embeddable_hosts_spec.rb`.

### Implementation for User Story 3

- [ ] T018 [US3] Add team, sign-in, commenting, feed, and intranet columns in `db/migrate/<timestamp>_add_embedded_conversation_host_settings.rb`, following [data-model.md](data-model.md): `EmbeddableHost.team_group_id`, `EmbeddableHost.sign_in_url`, `EmbeddableHost.commenting_enabled`, `EmbeddableHost.feed_url`, and `EmbeddableHost.intranet_enabled`.
- [ ] T019 [US3] Add host setting associations and validation in `app/models/embeddable_host.rb`; validate the sign-in/feed URLs, allow one team per host and group reuse across hosts, default commenting and intranet access off, and restrict team category choices to categories where the team can create topics, per [data-model.md](data-model.md) `EmbeddableHost.team_group_id`, `EmbeddableHost.sign_in_url`, `EmbeddableHost.commenting_enabled`, `EmbeddableHost.feed_url`, `EmbeddableHost.intranet_enabled`, and `EmbeddableHost.category_id`.
- [ ] T020 [US3] Implement host manager authorization for administrators and assigned group members in `app/policies/embeddable_host_policy.rb` and apply it to host reads and updates in `app/controllers/admin/embeddable_hosts_controller.rb`.
- [ ] T021 [US3] Extend host create/update serialization and add the key generation/rotation action in `app/controllers/admin/embeddable_hosts_controller.rb`, `app/serializers/embeddable_host_serializer.rb`, `app/services/embedded_conversations/reader_key_rotation.rb`, and `config/routes.rb`; reveal each generated private key only in its one response and retain the prior public key through the configured one-hour transition deadline using `EmbeddableHost.reader_public_key`, `EmbeddableHost.previous_reader_public_key`, and `EmbeddableHost.previous_reader_key_valid_until` from [data-model.md](data-model.md).
- [ ] T022 [US3] Record host team, key, and setting changes with the acting user and changed fields in `app/controllers/admin/embeddable_hosts_controller.rb` using the existing action-history mechanism.
- [ ] T023 [US3] Add host-team controls for sign-in URL, commenting, feed URL, intranet status, category, and reader-key rotation in `frontend/discourse/admin/components/admin-embedding-host-form.gjs`, `frontend/discourse/admin/components/embeddable-host.gjs`, `frontend/discourse/admin/templates/admin-embedding/index.gjs`, `frontend/discourse/admin/models/embedding.ts`, and `frontend/discourse/admin/adapters/embedding.js`.
- [ ] T024 [US3] Provide host-team setup and routine management guidance in `docs/embedded-conversations.md`.

**Checkpoint**: An assigned host team can operate its own host while administrator-only host creation and team assignment remain enforced.

---

## Phase 6: User Story 4 - Moderate comments for a host (Priority: P2)

**Goal**: Let assigned host teams handle flags and standard moderation actions only for their host's eligible article conversations.

**Independent Test**: Flag a comment under a host article, handle it as an assigned team member, verify hide/delete/close/pin/unlist actions are scoped to that host, then change team/category assignment and verify authority updates without removing access granted through another host.

### Tests for User Story 4

- [ ] T025 [P] [US4] Add Guardian, reviewable, and moderation request coverage for host-scoped flags and hide/delete/close/pin/unlist actions in `spec/lib/guardian/topic_guardian_spec.rb` and `spec/requests/embedded_conversations/host_moderation_spec.rb`.

### Implementation for User Story 4

- [ ] T026 [US4] Add topic-scoped host-team moderation checks in `lib/guardian/topic_guardian.rb`, requiring the topic's `TopicEmbed.embeddable_host_id` to match the host and its category to match the host's current `EmbeddableHost.category_id`.
- [ ] T027 [US4] Include eligible host topics in flag/reviewable scopes and apply the scoped authorization to moderation actions in `lib/guardian/flag_guardian.rb`, `app/models/reviewable_flagged_post.rb`, and `app/controllers/reviewables_controller.rb`; preserve staff permissions and existing moderation history.
- [ ] T028 [US4] Ensure team/category assignment changes immediately recalculate derived host moderation authority in `app/models/embeddable_host.rb` and `app/policies/embeddable_host_policy.rb`, preserving a group's authority where another assigned host still owns matching topics in the same category.

**Checkpoint**: Host teams can moderate only their eligible article conversations, and ordinary forum staff retain existing access.

---

## Phase 7: User Story 5 - Publish and understand article conversations (Priority: P3)

**Goal**: Import and update eligible articles from supported feeds, expose bounded feed diagnostics, and provide privacy-safe host reporting and exports.

**Independent Test**: Poll RSS, Atom, and an eligible sitemap; verify new topics and in-place article updates, capped failures and status; inspect 30-day and per-article reports and a period export with no email or IP.

### Tests for User Story 5

- [ ] T029 [P] [US5] Add feed polling, parser, import/update, cap, and failed-fetch coverage in `spec/jobs/scheduled/embedded_conversations/poll_embeddable_host_feeds_spec.rb` and `spec/services/embedded_conversations/feed_importer_spec.rb`.
- [ ] T030 [P] [US5] Add host report, feed-status, CSV redaction, and export audit coverage in `spec/requests/embedded_conversations/host_reports_spec.rb`.

### Implementation for User Story 5

- [ ] T031 [US5] Add latest feed diagnostic columns in `db/migrate/<timestamp>_add_embedded_conversation_feed_status.rb`, following [data-model.md](data-model.md): `EmbeddableHost.last_feed_checked_at`, `EmbeddableHost.last_feed_status`, `EmbeddableHost.last_feed_entry_count`, and `EmbeddableHost.last_feed_excerpt`.
- [ ] T032 [US5] Implement bounded RSS, Atom, and last-modified sitemap fetching and parsing in `app/services/embedded_conversations/fetch_feed.rb` and `app/services/embedded_conversations/parse_feed.rb`; enforce 5 MB response size, 100 new entries per check, the existing normalized host/path eligibility rules for `EmbeddableHost.host` in [data-model.md](data-model.md), redirect validation, and the configured polling interval.
- [ ] T033 [US5] Implement host-aware article create/update through `TopicEmbed.embed_url` URL identity, as defined in [data-model.md](data-model.md), and normal post creation/revision paths in `app/services/embedded_conversations/import_feed_entries.rb`, preserving discussion identity on article changes.
- [ ] T034 [US5] Add the scheduled host-feed polling job in `app/jobs/scheduled/poll_embeddable_host_feeds.rb` using the configured interval in its `Jobs::Scheduled` cadence.
- [ ] T035 [US5] Implement host-scoped private-network retrieval for explicitly intranet-enabled hosts in `app/services/embedded_conversations/fetch_intranet_resource.rb`; validate every feed, article, asset, and redirect URL and retain the same response/time caps.
- [ ] T036 [US5] Persist sanitized latest check time, status, accepted entry count, and a maximum 2,000-character response excerpt in `app/models/embeddable_host.rb` and `app/services/embedded_conversations/update_feed_status.rb`, following [data-model.md](data-model.md): `EmbeddableHost.last_feed_checked_at`, `EmbeddableHost.last_feed_status`, `EmbeddableHost.last_feed_entry_count`, and `EmbeddableHost.last_feed_excerpt`.
- [ ] T037 [US5] Implement host-scoped per-article comments, 30-day active commenters, sign-in counts, and continuation-rate queries in `app/services/embedded_conversations/host_activity_report.rb`; use `EmbeddableHostReader.first_continued_at` and exclude `EmbeddableHostReader.external_id` except in the permitted export described by [data-model.md](data-model.md).
- [ ] T038 [US5] Implement manager-only feed status, report, and streamed period CSV endpoints in `app/controllers/admin/embedded_conversation_reports_controller.rb`, `app/serializers/embedded_conversation_report_serializer.rb`, and `config/routes.rb`; export only permitted public profile data, host reader ID, comment count, and latest comment time, never email or IP.
- [ ] T039 [US5] Record commenter-list downloads in the site's action history with the acting user and selected period in `app/controllers/admin/embedded_conversation_reports_controller.rb`.
- [ ] T040 [US5] Add the host reports route, controller, and template in `frontend/discourse/admin/routes/admin-embedding/reports.js`, `frontend/discourse/admin/controllers/admin-embedding/reports.js`, and `frontend/discourse/admin/templates/admin-embedding/reports.gjs`; add report data access in `frontend/discourse/admin/models/embedding.ts` and `frontend/discourse/admin/adapters/embedding.js`.

**Checkpoint**: Eligible feed articles stay synchronized with their discussions, while host teams can inspect feed health and privacy-safe activity reports.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Validate the feature end-to-end and close cross-story integration gaps.

- [ ] T041 Complete the host credential, moderation, feed, reporting, privacy, and operator guidance in `docs/embedded-conversations.md` against `specs/001-embedded-conversations/quickstart.md` and `specs/001-embedded-conversations/contracts/embedded-conversations.md`.
- [ ] T042 Verify the feature-off compatibility path, authorization-safe embed caching, host-team access boundaries, key rotation, intranet URL validation, export redaction, and documented end-to-end scenarios in `specs/001-embedded-conversations/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 defines the feature gate and shared administrator limits.
- **Foundational (Phase 2)**: T002–T004 depend on setup and block user-story implementation.
- **User Stories (Phases 3–7)**: All depend on Phase 2. US1 and US2 are both P1 and can proceed in parallel after the foundation; US3, US4, and US5 can also proceed in parallel after the foundation where their files do not overlap. US4 depends on US3's host team/category fields (T018–T019), and US5 depends on US3's feed/intranet configuration (T018–T019).
- **Polish (Phase 8)**: Depends on all desired stories being complete.

### User Story Dependencies

- **US1 (P1)**: Depends on shared host-reader identity and embed dispatch (T002–T004); independent of all other stories.
- **US2 (P1)**: Depends on embed dispatch (T004); independent of US1's credential flow and of the later stories.
- **US3 (P2)**: Depends on the shared host model (T003); establishes the host team/category and feed configuration used by US4 and US5.
- **US4 (P2)**: Depends on US3's host team and destination-category fields (T018–T019), plus shared `TopicEmbed` host ownership (T002).
- **US5 (P3)**: Depends on US3's feed URL, intranet, and category configuration (T018–T019), plus shared `TopicEmbed` host ownership (T002).

### Parallel Opportunities

- T005 and T006 can run in parallel; both precede US1 implementation.
- T016 and T017 can run in parallel; both precede US3 implementation.
- T029 and T030 can run in parallel; both precede US5 implementation.
- After Phase 2, US1 and US2 can be implemented in parallel. US3 can proceed alongside them; US4 and US5 can start once their US3 schema/configuration prerequisites are complete.
- Within US5, feed polling/import work (T032–T036) and reporting work (T037–T039) can proceed in parallel after the required schema and host configuration exist.

---

## Parallel Example: User Story 1

```text
Task: T005 Add request and service tests in spec/requests/embedded_conversations/host_sessions_controller_spec.rb and spec/services/embedded_conversations/host_reader_linker_spec.rb
Task: T006 Add embed UI tests in frontend/discourse/tests/acceptance/embedded-conversations-test.js
```

## Parallel Example: User Story 5

```text
Task: T032 Implement bounded feed fetch and parsing in app/services/embedded_conversations/fetch_feed.rb and app/services/embedded_conversations/parse_feed.rb
Task: T037 Implement host activity reporting in app/services/embedded_conversations/host_activity_report.rb
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete User Story 1 to deliver host reader recognition, commenting, and continuation.
3. Validate the US1 independent test and the related scenarios in `quickstart.md`.
4. Deliver US2 alongside or immediately after US1 so category-restricted conversations remain private before enabling the feature for restricted categories.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Deliver US1 reader authentication and commenting, then US2 restricted-category privacy.
3. Deliver US3 host-team management and US4 scoped moderation.
4. Deliver US5 feed ingestion, status, reporting, and exports.
5. Keep `embedded_conversations_enabled` off until the desired stories and cross-cutting privacy/security checks are complete.

### Suggested MVP Scope

US1 is the smallest product increment that demonstrates the central reader benefit. For any rollout involving restricted categories, include US2 before enabling the feature; category visibility remains authoritative in every increment.

---

## Notes

- Tests are included because `quickstart.md` specifies automated feature coverage. Each story's tests precede its implementation tasks.
- Data-model citations identify the canonical source of constrained field behavior; task-specific additions do not replace or contradict those definitions.
- No migration is added for the transport-only embedded session or derived commenter activity; the design uses signed values and Redis continuation codes for those flows.
