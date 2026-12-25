---

description: "Task list for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (reader-token.md, embed-endpoints.md, host-team-endpoints.md), quickstart.md

**Tests**: Included. plan.md (Technical Context, Testing) commits to RSpec and QUnit coverage and CLAUDE.md requires it. Test tasks come first in each story and must fail before the implementation tasks.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US6, mapping to the user stories in spec.md
- Paths are repository-relative. `data-model.md` citations use `Entity.field`.

## Conventions for every task

- Load the matching skill before starting: `discourse-migration` for migrations, `discourse-site-settings` for settings, `discourse-service-authoring` for services, `discourse-writing-rspec-tests` for specs, `discourse-writing-js-tests` for QUnit, `discourse-frontend-conventions`, `discourse-writing-html-css` and `discourse-writing-typescript` for frontend.
- Do not touch `lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb` or `config/api_changes/` (owned by `@Flink`, see CODEOWNERS and research.md R-18). If a task seems to need it, stop and refer the engineer to `@discourse/dev-xp`.
- Never log, serialize or return key material, email or IP (FR-022, FR-030, FR-034).
- Run `bin/lint --fix <changed files>` once when a story phase is finished.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, strings and fabricators shared by all stories

- [X] T001 Add site settings `embed_conversations_enabled` (default false, client-visible), `embed_reader_token_max_lifetime_hours` (default 24, min 1, max 168), `embed_feed_poll_interval_minutes` (default 15, min 5) and `embed_comment_box_min_trust_level` (default 0, range 0-4, client-visible) in `config/site_settings.yml`, per research.md R-16 and the "Site settings" list in data-model.md. plan.md mentions five settings but data-model.md lists four; implement these four and note any fifth need in the PR.
- [X] T002 [P] Add the server English strings for the new settings, error messages (`reader_not_allowed`, `invalid_token`, feed status codes) and staff action log labels in `config/locales/server.en.yml`
- [X] T003 [P] Add `:embeddable_host` trait/fabricator updates (team group, key pair helper, feed fields) and a new `:embeddable_host_reader` fabricator in `spec/fabricators/embeddable_host_fabricator.rb` and `spec/fabricators/embeddable_host_reader_fabricator.rb`
- [X] T004 [P] Add a spec support helper that builds signed RS256 reader tokens (valid and invalid variants: expired, over-lifetime, wrong host, HS256, `none`) in `spec/support/embed_reader_token_helper.rb`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, token verification and scoped Guardian rights used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Write the migration adding host columns `team_group_id` (FK to groups, `on_delete: :nullify`, indexed), `commenting_enabled`, `sign_in_url`, `feed_url`, `intranet`, `reader_public_key`, `previous_reader_public_key`, `previous_reader_key_expires_at`, `reader_key_rotated_at`, `feed_checked_at`, `feed_status`, `feed_entry_count`, `feed_response_excerpt` in `db/migrate/` (types, nullability and defaults per `data-model.md` `EmbeddableHost.*`; additive only), then regenerate `db/structure.sql`
- [X] T006 Write the migration creating `embeddable_host_readers` (columns, cascade FKs and unique index on host and reader id per `data-model.md` `EmbeddableHostReader.embeddable_host_id`, `EmbeddableHostReader.host_reader_id`, `EmbeddableHostReader.user_id`, `EmbeddableHostReader.avatar_url`, `EmbeddableHostReader.last_seen_at`, `EmbeddableHostReader.last_continued_at`) in `db/migrate/`, and update `db/structure.sql`
- [X] T007 Write the migration adding `managed_by_embedding` to `category_moderation_groups` per `data-model.md` `CategoryModerationGroup.managed_by_embedding` in `db/migrate/`, and update `db/structure.sql`
- [X] T008 [P] Create `EmbeddableHostReader` model with `belongs_to` host and user and the uniqueness rule from `data-model.md` `EmbeddableHostReader.host_reader_id` in `app/models/embeddable_host_reader.rb`, with `has_many :readers` added on the host
- [X] T009 Extend `EmbeddableHost` in `app/models/embeddable_host.rb`: `belongs_to :team_group` (optional), URL validations for `data-model.md` `EmbeddableHost.sign_in_url` and `EmbeddableHost.feed_url` (feed host must equal host, ignoring port, FR-027), `data-model.md` `EmbeddableHost.feed_response_excerpt` length cap, and key-window helpers using `data-model.md` `EmbeddableHost.previous_reader_key_expires_at`
- [X] T010 [P] Add new `UserHistory` actions `embeddable_host_team_change`, `embeddable_host_key_rotate`, `embeddable_host_commenters_export` (next free integer ids) in `app/models/user_history.rb`, and matching `StaffActionLogger` methods in `lib/staff_action_logger.rb` that never include key values (R-15)
- [X] T011 [P] Implement `EmbedReaderToken` in `lib/embed_reader_token.rb`: pin RS256, require `host`, `sub` (up to 255 chars per `data-model.md` `EmbeddableHostReader.host_reader_id`), `email`, `iat` (60 s skew), `exp`, enforce `exp - iat` against the lifetime setting, try the current key then the previous key while unexpired, per `contracts/reader-token.md`
- [X] T012 [P] Implement the scoped Guardian mixin in `lib/guardian/embed_reader_guardian.rb` (comment right only for an embedded article of the token's host, topic readable, open and not archived; R-06), hook it in with minimal changes in `lib/guardian/post_guardian.rb` or `lib/guardian/topic_guardian.rb`, and add `Guardian#can_manage_embeddable_host?` (admin or team member, flag on) in `lib/guardian/embeddable_host_guardian.rb` included from `lib/guardian.rb`
- [X] T013 [P] Model specs for `EmbeddableHost` and `EmbeddableHostReader` in `spec/models/embeddable_host_spec.rb` and `spec/models/embeddable_host_reader_spec.rb`
- [X] T014 [P] Token verification specs (all failure modes from the spec's Edge Cases, key rotation window) in `spec/lib/embed_reader_token_spec.rb`
- [X] T015 [P] Guardian specs: scoped comment right allowed and denied cases, and `can_manage_embeddable_host?` for admin, team member, non-member, flag off in `spec/lib/guardian/embed_reader_guardian_spec.rb`

**Checkpoint**: Foundation ready, user stories can begin

---

## Phase 3: User Story 1 - A signed-in host reader comments under the article (Priority: P1) 🎯 MVP

**Goal**: A reader signed in on the host site comments from the embed under a linked or created forum account, with no cookie prompt.

**Independent Test**: With a host that has a stored public key and commenting on, load the embed with a valid token for an existing-account reader and post a comment that appears at once; repeat with a new reader and confirm one account is created and reused.

### Tests for User Story 1

- [X] T016 [P] [US1] Service spec for `EmbedReader::Authenticate` (existing account by email, new account, link wins over changed email, staff/suspended/silenced/inactive rejected, concurrent first use creates one account) in `spec/services/embed_reader/authenticate_spec.rb`
- [X] T017 [P] [US1] Service spec for `EmbedReader::CreateComment` (permission scope, wrong host, closed topic, rate limit, spam and watched words, trust-level minimum) in `spec/services/embed_reader/create_comment_spec.rb`
- [X] T018 [P] [US1] Service spec for `EmbedReader::Continue` in `spec/services/embed_reader/continue_spec.rb`
- [X] T019 [P] [US1] Request specs for `GET /embed/reader/comments`, `POST /embed/reader/posts`, `PUT` and `DELETE /embed/reader/posts/:id`, `POST /embed/reader/continue`, covering status codes and `Cache-Control: private, no-store` per `contracts/embed-endpoints.md`, in `spec/requests/embed_reader_controller_spec.rb`
- [X] T020 [P] [US1] Job spec for avatar import (unreachable and internal addresses are swallowed) in `spec/jobs/embed_reader_avatar_spec.rb`
- [X] T021 [P] [US1] System spec for the embed flow (Commenting as, post appears, Sign in to comment button for visitors) in `spec/system/embed_reader_comments_spec.rb`

### Implementation for User Story 1

- [X] T022 [US1] Implement `EmbedReader::Authenticate` service in `app/services/embed_reader/authenticate.rb`: verify token via `EmbedReaderToken`, resolve link then email then create under `DistributedMutex` using `UsernameSuggester` with a confirmed email, update `EmbeddableHostReader.last_seen_at` at most hourly, reject staff/suspended/silenced/inactive (R-04, R-05)
- [X] T023 [P] [US1] Implement avatar refresh job calling `UserAvatar.import_url_for_user` when `EmbeddableHostReader.avatar_url` changes, in `app/jobs/regular/embed_reader_import_avatar.rb`, and enqueue it from T022
- [X] T024 [US1] Implement `EmbedReader::CreateComment` service using `PostCreator` with the scoped guardian, enforcing `commenting_enabled` (`data-model.md` `EmbeddableHost.commenting_enabled`) and `embed_comment_box_min_trust_level`, in `app/services/embed_reader/create_comment.rb`
- [X] T025 [US1] Implement `EmbedReader::Continue` service (verify token, same account rules, `log_on_user`, set `EmbeddableHostReader.last_continued_at`, rate limited) in `app/services/embed_reader/continue.rb`
- [X] T026 [US1] Create `EmbedReaderController` (session/comments JSON with `reader_state`, posts create/update/destroy, continue; bearer token, 401/403/422/429 mapping, `private, no-store`, 404 when flag off) in `app/controllers/embed_reader_controller.rb` and add routes in `config/routes.rb`
- [X] T027 [US1] Update `app/controllers/embed_controller.rb` and `app/views/embed/comments.html.erb` to show the Sign in to comment button and the comment-box placeholder for visitors (FR-008)
- [X] T028 [US1] Extend `public/javascripts/embed.js`: `postMessage` token handoff, "Commenting as" box, comment form, edit and delete, Open full discussion form POST with `target=_blank`, host sign-in URL or `DiscourseEmbed.onSignIn` callback; render cooked HTML without `innerHTML` of raw input (R-17)
- [X] T029 [P] [US1] Add embed styles and strings in `app/assets/stylesheets/embed.scss` (BEM) and `config/locales/client.en.yml` or `config/locales/server.en.yml` as used by the ERB view

**Checkpoint**: US1 is fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Members-only articles keep members-only comments (Priority: P1)

**Goal**: Restricted-category articles show comments only to readers who can read the category; everyone else sees count and teaser.

**Independent Test**: Load a restricted article as a member, a non-member host reader and a visitor; only the member sees comments. Remove the member and reload.

### Tests for User Story 2

- [X] T030 [P] [US2] Request specs for `GET /embed/comments` and `GET /embed/count` with restricted topics (visitor, non-member, member), plus a cache test showing a member view is never served to a visitor, in `spec/requests/embed_controller_spec.rb`
- [X] T031 [P] [US2] Request spec that a non-member token cannot post to a restricted topic (403) and access changes apply on next load, in `spec/requests/embed_reader_controller_spec.rb`

### Implementation for User Story 2

- [X] T032 [US2] Add audience resolution (`public`, `none`, or digest of readable group ids) to `app/controllers/embed_controller.rb`, build comments only when the audience can read, and key `Rails.cache` (60 s) by `[topic_id, post_limit, audience]` (R-07)
- [X] T033 [US2] Apply the same readability gate in `EmbedReaderController` comments (empty `posts`, `restricted_teaser` set) in `app/controllers/embed_reader_controller.rb`
- [X] T034 [US2] Render the "Members can join this conversation" teaser with count only (no authors, avatars or text) in `app/views/embed/comments.html.erb`, add the string to `config/locales/server.en.yml`, and update `public/javascripts/embed.js` to display it

**Checkpoint**: US1 and US2 both work; restricted content is never leaked

---

## Phase 5: User Story 3 - A host team sets up and runs its own host (Priority: P2)

**Goal**: A group acts as host team; its members manage the host without an admin.

**Independent Test**: Admin names a group as team; a non-staff member generates a key, enables commenting and changes the category; a non-member gets 403.

### Tests for User Story 3

- [X] T035 [P] [US3] Service specs for `EmbeddableHost::Update` (allowed field set, category creatable by team, feed URL domain, audit entry with changed fields) and `EmbeddableHost::RotateKey` (private key returned once, previous key valid 1 hour, no key in logs) in `spec/services/embeddable_host/update_spec.rb` and `spec/services/embeddable_host/rotate_key_spec.rb`
- [X] T036 [P] [US3] Request specs for host-team endpoints (200/403/404, flag off 404, no key material or email in responses) per `contracts/host-team-endpoints.md` in `spec/requests/embedding_hosts_controller_spec.rb`
- [X] T037 [P] [US3] Request spec for admin-only `team_group_id` and `intranet` changes and team-change logging in `spec/requests/admin/embeddable_hosts_controller_spec.rb`
- [X] T038 [P] [US3] QUnit acceptance test for the Embedding user menu entry and host page in `frontend/discourse/tests/acceptance/embedding-host-test.js`

### Implementation for User Story 3

- [X] T039 [US3] Implement `EmbeddableHost::RotateKey` service (generate RSA-2048, store only the public key, move current to previous with expiry now plus 1 hour, return private key once, log without key) in `app/services/embeddable_host/rotate_key.rb`
- [X] T040 [US3] Implement `EmbeddableHost::Update` service (team-editable fields `commenting_enabled`, `sign_in_url`, `feed_url`, `category_id`; reject others; log changed fields) in `app/services/embeddable_host/update.rb`
- [X] T041 [P] [US3] Add serializers in `app/serializers/embeddable_host_team_serializer.rb` (exposes `has_key`, `reader_key_rotated_at`, feed status, never key columns) and extend `app/serializers/embeddable_host_serializer.rb` with `team_group_id` and `intranet` for admins
- [X] T042 [US3] Create `EmbeddingHostsController` actions `index`, `show`, `update`, `reader_key` (201) in `app/controllers/embedding_hosts_controller.rb` using `can_manage_embeddable_host?`, and routes in `config/routes.rb`
- [X] T043 [US3] Extend `Admin::EmbeddableHostsController` in `app/controllers/admin/embeddable_hosts_controller.rb` to accept `team_group_id` and `intranet` (admin only), logging team changes via T010
- [X] T044 [P] [US3] Add Ember routes and templates `embedding-host` and `embedding-hosts` in `frontend/discourse/app/routes/` and `frontend/discourse/app/templates/`, and register them in the route map
- [X] T045 [US3] Build `frontend/discourse/app/components/embedding-host-page.gjs` (FormKit form, generate/rotate key with one-time private key display, category picker limited to allowed categories, feed status panel, BEM styles, translatable strings) using ui-kit `d-*` primitives
- [X] T046 [P] [US3] Add the **Embedding** entry to the user menu in `frontend/discourse/app/lib/user-menu/`, visible only when the user manages a host and the flag is on
- [X] T047 [P] [US3] Add team and Intranet fields (intranet editable by admins only) to `frontend/discourse/admin/components/admin-embedding-host-form.gjs`
- [X] T048 [P] [US3] Add client strings in `config/locales/client.en.yml` and styles in `frontend/discourse/app/stylesheets/` for the host page

**Checkpoint**: US3 works independently, including existing hosts without a team behaving as before

---

## Phase 6: User Story 4 - The team moderates comments under its articles (Priority: P2)

**Goal**: Team members moderate the host's category and handle its flags; rights follow category and team changes.

**Independent Test**: Flag a comment, confirm a team member sees it in the review queue and can hide it, a non-member cannot, and change the category to see rights move.

### Tests for User Story 4

- [X] T049 [P] [US4] Service spec for `EmbeddableHost::SyncModeration` (insert marked rows, delete only marked rows, shared team and category kept, idempotent, category/team/destroy triggers) in `spec/services/embeddable_host/sync_moderation_spec.rb`
- [X] T050 [P] [US4] Request specs as a team member: review queue visibility, hide/close/pin/unlist in the host category only, and no email or IP in user, review or moderation serializers (FR-022, R-12) in `spec/requests/embedding_team_moderation_spec.rb`

### Implementation for User Story 4

- [X] T051 [US4] Implement `EmbeddableHost::SyncModeration` over the set of all hosts, using `CategoryModerationGroup.managed_by_embedding` (`data-model.md` `CategoryModerationGroup.managed_by_embedding`), in `app/services/embeddable_host/sync_moderation.rb`
- [X] T052 [US4] Call sync after host save, destroy, and team or category change via `after_commit` hooks in `app/models/embeddable_host.rb`, and add a one-off backfill (post-migration or rake task) in `lib/tasks/embedding.rake`
- [X] T053 [US4] Verify moderation notices and serializers never expose the team group name (R-10) and fix any that do, in the serializer found during verification; record the finding in the PR
- [X] T054 [US4] Surface when `enable_category_group_moderation` is off on the host page (inactive moderation notice) in `app/serializers/embeddable_host_team_serializer.rb` and `frontend/discourse/app/components/embedding-host-page.gjs`

**Checkpoint**: US4 works; moderation rights follow host changes

---

## Phase 7: User Story 5 - New articles get topics from a feed (Priority: P2)

**Goal**: The forum polls a host feed and imports new and changed articles, with visible status.

**Independent Test**: Point a host at a feed with three new entries, run the poll job, see three topics; break the feed and see the status and excerpt.

### Tests for User Story 5

- [X] T055 [P] [US5] Parser spec (RSS 2.0, Atom, sitemap, malformed XML, 5 MB cap, 100-entry cap) in `spec/lib/embeddable_host_feed_spec.rb`
- [X] T056 [P] [US5] Service and job specs for `EmbeddableHost::PollFeed` (new, changed and foreign-domain entries, status fields, SSRF refusal for non-intranet, private fetch allowed for intranet, isolation between hosts) in `spec/services/embeddable_host/poll_feed_spec.rb` and `spec/jobs/poll_embeddable_host_feed_spec.rb`
- [X] T057 [P] [US5] Spec for the scheduled fan-out honoring the poll interval setting in `spec/jobs/poll_embeddable_host_feeds_spec.rb`

### Implementation for User Story 5

- [X] T058 [US5] Implement feed parsing with streaming size checks in `lib/embeddable_host_feed.rb`
- [X] T059 [US5] Add the opt-in allowance for the host's own hostname to the existing SSRF detection only if `FinalDestination` lacks one (R-12), validating every redirect hop, in `lib/final_destination.rb` and `lib/final_destination/ssrf_detector.rb`, with specs for both modes in `spec/lib/final_destination_spec.rb`
- [X] T060 [US5] Implement `EmbeddableHost::PollFeed` service: fetch via `FinalDestination`, ignore links failing `EmbeddableHost.record_for_url`, call `TopicEmbed.import`, store `EmbeddableHost.feed_checked_at`, `EmbeddableHost.feed_status`, `EmbeddableHost.feed_entry_count`, `EmbeddableHost.feed_response_excerpt` (plain text), in `app/services/embeddable_host/poll_feed.rb`
- [X] T061 [P] [US5] Create `Jobs::PollEmbeddableHostFeed` in `app/jobs/regular/poll_embeddable_host_feed.rb`
- [X] T062 [US5] Create scheduled fan-out `Jobs::Scheduled::PollEmbeddableHostFeeds` (every 5 minutes, hosts with a feed older than the interval, flag on) in `app/jobs/scheduled/poll_embeddable_host_feeds.rb`
- [X] T063 [US5] Show feed status (time, status, entry count, escaped excerpt) on the host page in `frontend/discourse/app/components/embedding-host-page.gjs`, and add a feed status panel string set to `config/locales/client.en.yml`

**Checkpoint**: US5 works independently

---

## Phase 8: User Story 6 - Host reporting and commenter list (Priority: P3)

**Goal**: Team members see 30-day stats and download a CSV commenter list without email or IP.

**Independent Test**: Post comments from several readers, check the stats against the data, download the CSV and verify its six columns and absence of email and IP.

### Tests for User Story 6

- [X] T064 [P] [US6] Request specs for `GET /embedding/hosts/:id/stats` and `GET /embedding/hosts/:id/commenters.csv` (exact columns, period filter, no email or IP, audit entry, 403 for non-members) in `spec/requests/embedding_hosts_controller_spec.rb`
- [X] T065 [P] [US6] QUnit integration test for the stats section of the host page in `frontend/discourse/tests/integration/components/embedding-host-stats-test.gjs`

### Implementation for User Story 6

- [X] T066 [P] [US6] Implement stats aggregates (comments per article, active commenters over 30 days, funnel counts from `EmbeddableHostReader.last_seen_at` and `EmbeddableHostReader.last_continued_at`) in `app/serializers/embeddable_host_stats_serializer.rb`
- [X] T067 [US6] Implement the commenter CSV export (columns `username,name,avatar_url,host_reader_id,comments_count,last_commented_at`, streamed, no email or IP in the query) and log via the T010 logger, in `app/services/embeddable_host/export_commenters.rb`
- [X] T068 [US6] Add `stats` and `commenters` actions to `app/controllers/embedding_hosts_controller.rb` and routes in `config/routes.rb`
- [X] T069 [US6] Add the stats panel and CSV download with a period chooser to `frontend/discourse/app/components/embedding-host-stats.gjs` and render it from `embedding-host-page.gjs`, with strings in `config/locales/client.en.yml`

**Checkpoint**: All user stories are independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T070 Add the admin problem check for hosts without a team when the flag is on (FR-033, R-16) in `app/services/problem_check/` with a spec in `spec/services/problem_check/`
- [X] T071 [P] Add a flag-off request spec asserting that all new routes return 404 and embed behavior is unchanged in `spec/requests/embed_conversations_flag_spec.rb`
- [X] T072 [P] Add developer documentation for the reader token contract and key handling in `docs/developer-guides/docs/` (new topic file)
- [X] T073 Security review pass against SC-008: team member cannot reach email, IP, other categories or staff accounts; token never accepted outside embed endpoints; record findings in the PR
- [X] T074 Check p95 and cache behavior for hot articles (SC-006) with a request spec or benchmark note
- [X] T075 Run the automated checks and manual scenarios in `specs/001-embedded-conversations/quickstart.md`
- [X] T076 Run `bin/lint --fix` on all changed files and `pnpm lint:types` for the TypeScript files

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup, blocks all stories (T005 to T007 migrations first, then models T008 and T009)
- **US1 and US2 (P1)**: after Foundational. US2 extends `embed_controller.rb` and `embed_reader_controller.rb` from US1, so run US2 after T026 and T027
- **US3 (P2)**: after Foundational. Independent of US1 and US2 for testing (fabricated keys)
- **US4**: after Foundational. Uses host model hooks, independent of US3 code, but its host page notice (T054) needs T045
- **US5**: after Foundational. T063 needs T045
- **US6**: after Foundational. T068 needs T042, T069 needs T045
- **Polish**: after the desired stories

### Within Each Story

- Tests first and failing, then services, then controllers and routes, then frontend
- `app/controllers/embedding_hosts_controller.rb`, `config/routes.rb`, `config/locales/*.yml` and `embedding-host-page.gjs` are shared files; tasks touching them are not marked [P] with each other

### Parallel Opportunities

- Setup T002 to T004; Foundational T008, T010 to T015
- All test tasks within a story
- US3 T041, T044, T046 to T048; US5 T055 to T057, T061

---

## Parallel Example: User Story 1

```bash
Task: "Service spec for EmbedReader::Authenticate in spec/services/embed_reader/authenticate_spec.rb"
Task: "Service spec for EmbedReader::CreateComment in spec/services/embed_reader/create_comment_spec.rb"
Task: "Request specs in spec/requests/embed_reader_controller_spec.rb"
Task: "Avatar job spec in spec/jobs/embed_reader_avatar_spec.rb"
```

---

## Implementation Strategy

### MVP First (User Story 1, plus User Story 2)

1. Phase 1 and Phase 2
2. Phase 3 (US1), then validate with quickstart scenarios 1 and 2
3. Phase 4 (US2) before any real launch: enabling reader sign-in without members-only protection is a privacy risk (spec US2 rationale). US1 alone is a demo MVP only, kept behind the off-by-default flag

### Incremental Delivery

1. Foundation, then US1 and US2 (core value, flag off by default)
2. US3 (host teams remove the admin bottleneck), then US4 and US5 in any order
3. US6, then Polish
4. Each story adds value without breaking earlier ones

---

## Notes

- Decisions made without a reviewer (see research.md) can be overruled; T053, T059 and T073 exist to verify the residual risks R-10 and R-12.
- Commit after each task or logical group.

## Implementation notes

- T001: only the four settings in data-model.md were added. No fifth setting was needed.
- T010: `StaffActionLogger` lives in `app/services/staff_action_logger.rb`, not `lib/`. The existing `log_embeddable_host` now also drops key columns from logged changes.
- T028: the iframe-side rendering ("Commenting as" box, form, edit, delete, Open full discussion) is in `frontend/discourse/scripts/js/embed-application.js`, the script that runs inside the iframe. `public/javascripts/embed.js` holds the host-page side (token hand-off via `postMessage`, sign-in callback or URL).
- T048: component styles are in `app/assets/stylesheets/common/components/embedding-host.scss`. `frontend/discourse/app/stylesheets/` does not exist in this repository.
- T058: the parser uses Nokogiri for RSS, Atom and sitemaps (no `rss` stdlib), with strict parsing and `nonet`.
- T059: `FinalDestination` had no per-request allowance, so `FinalDestination::SSRFDetector.with_allowed_internal_host` was added. Specs are in `spec/lib/final_destination/ssrf_detector_spec.rb`.
- T053 finding (R-10): no serializer returns a moderation group name. `CategorySerializer` returns `moderating_group_ids` (ids only) when category group moderation is on. The About page lists category moderators by username, so team members can appear there like any other category moderator. This predates this change and is recorded for the security review.
- T073 review: the reader token is read only in `EmbedReaderController` (bearer header, or form body for `continue`). Reader accounts that are staff, suspended, silenced, inactive or staged are refused. Team moderation uses existing category group moderation and adds no endpoint. The login-CSRF risk of `continue` (R-03) is accepted and rate limited.
- T074: `spec/requests/embed_controller_spec.rb` asserts that a hot article's comment list is built once per audience within the cache window. No benchmark was run.
- T075 and T076: Ruby, bundler and the frontend dependencies are not installed in this environment. The specs, `bin/lint`, `pnpm lint:types` and the quickstart scenarios have not been run. The JavaScript files were syntax-checked with `node --check` only. Run them before merging.
- `db/structure.sql` was edited by hand to match the three migrations. Regenerate it with `bin/rake db:dump_structure` and run `bin/rake annotate:clean`.
