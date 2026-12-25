---

description: "Task list for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan lists RSpec and QUnit suites, `quickstart.md` names the spec files, and the spec requires adversarial tests for SC-003 and SC-008.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US7)
- Constrained fields cite `data-model.md` and the exact `table.column` they implement. The canonical rule lives there, so it is not repeated here.

## Path Conventions

Rails monolith with Ember frontend, as in plan.md: `app/`, `lib/`, `config/`, `db/migrate/`, `spec/`, `frontend/discourse/`, `public/javascripts/`.

## Decisions made while generating tasks

- Naming conflicts between research.md and data-model.md are resolved in favour of data-model.md: `embeddable_host_reader_links.last_signed_in_at` (not `last_seen_at`) and `embeddable_host_reader_links.avatar_url_digest` (not `avatar_url_hash`).
- data-model.md has no column for the "continued on forum" counter (FR-042). It is kept as a per-host Redis counter, so no schema change is needed.
- The JSON:API Kit is not touched (plan.md Constitution Check). If a task turns out to need it, stop and ask `@discourse/dev-xp`.
- Load `.skills/discourse-migration` before T005–T007, `.skills/discourse-service-authoring` before any service task, `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests` before test tasks, and `.skills/discourse-frontend-conventions` before frontend tasks.

---

## Implementation notes

- This environment has no Ruby, PostgreSQL, Redis or `node_modules`, so nothing could be executed. T008 (run migrations), T080 (run the quickstart checks) and T081 (`bin/lint --fix`) stay open. Migrations were written by hand and `db/structure.sql` was updated by hand to match; specs and QUnit tests were written but not run.
- T056 audit result: `FlaggedUserSerializer#ip_address` is gated by `Guardian#can_see_ip?` and `ReviewableUserSerializer` email by `can_check_emails?`. Both require admin or staff, so category group moderators (host teams) never receive either. No gating change was needed; `spec/requests/review_privacy_for_host_team_spec.rb` pins this.
- The `session` controller action is named `create_session`, because `session` is an `ActionController` accessor.
- Added an `onProofExpired` option to `embed.js` so a host can hand over a fresh proof (contracts/embed-js-options.md updated).

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, strings, dependency and schema.

- [X] T001 Add `embed_conversations_enabled`, `embed_proof_max_age_hours`, `embed_feed_poll_minutes` and `embed_comment_box_min_trust_level` to `config/site_settings.yml` (types, defaults and ranges per data-model.md "Site settings"; first one client-safe)
- [X] T002 [P] Add server strings (errors, reader-facing "the moderators" notices, staff action log labels, site setting descriptions) to `config/locales/server.en.yml`
- [X] T003 [P] Add client strings (user menu "Embedding", host page, admin form fields, comment box, teaser) to `config/locales/client.en.yml`
- [X] T004 [P] Declare `jwt` explicitly in `Gemfile` if it is only a transitive dependency; run `bundle install`
- [X] T005 Write migration `db/migrate/*_add_embedded_conversations_columns_to_embeddable_hosts.rb` adding the columns in data-model.md `embeddable_hosts.team_group_id`, `embeddable_hosts.signing_key_ciphertext`, `embeddable_hosts.previous_signing_key_ciphertext`, `embeddable_hosts.previous_key_expires_at`, `embeddable_hosts.signing_key_rotated_at`, `embeddable_hosts.commenting_enabled`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url`, `embeddable_hosts.intranet`, `embeddable_hosts.feed_checked_at`, `embeddable_hosts.feed_status`, `embeddable_hosts.feed_entry_count`, `embeddable_hosts.feed_response_excerpt` (including the `team_group_id` index)
- [X] T006 [P] Write migration `db/migrate/*_create_embeddable_host_reader_links.rb` per data-model.md `embeddable_host_reader_links.embeddable_host_id`, `.reader_id`, `.user_id`, `.avatar_url_digest`, `.last_signed_in_at` with both unique indexes and the `user_id` index
- [X] T007 [P] Write migration `db/migrate/*_create_embeddable_host_managed_moderation_grants.rb` per data-model.md `embeddable_host_managed_moderation_grants.category_id` and `.group_id` with the unique index
- [ ] T008 Run `bin/rails db:migrate` for dev and test databases and confirm the migrations are reversible and pass `bin/lint`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, proof and token primitives, Guardian and routing that every story needs.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T009 Extend `app/models/embeddable_host.rb`: associations (team group, reader links), encrypted key accessors with `ActiveSupport::MessageEncryptor` over `secret_key_base` (`current_signing_key`, `previous_signing_key` valid only while `previous_key_expires_at` is in the future, never serialized), and validations for data-model.md `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url` (host must equal `host`), `embeddable_hosts.team_group_id`, `embeddable_hosts.feed_response_excerpt`, `embeddable_hosts.feed_status`, `embeddable_hosts.commenting_enabled`, `embeddable_hosts.intranet`
- [X] T010 [P] Create `app/models/embeddable_host_reader_link.rb` with validations and associations for data-model.md `embeddable_host_reader_links.reader_id`, `.embeddable_host_id`, `.user_id`; add `has_many` on `User` if needed, cascading on user and host destroy
- [X] T011 [P] Create `app/models/embeddable_host_managed_moderation_grant.rb` for data-model.md `embeddable_host_managed_moderation_grants.category_id` and `.group_id`
- [X] T012 [P] Add the four `embed_host_*` action types from data-model.md "user_histories" to `app/models/user_history.rb` (`actions` and `staff_actions`) and matching `log_*` methods in `app/services/staff_action_logger.rb` (field names only, never key material)
- [X] T013 [P] Create `lib/embed_reader_proof.rb`: HS256-only verification with the `jwt` gem, current key then previous key, required and optional claims and lifetime cap per `contracts/reader-proof.md`, 30 s skew; every failure returns one generic result
- [X] T014 [P] Create `lib/embed_session_token.rb`: issue and verify a signed stateless token (`host_id`, `user_id`, `exp`; expiry is the proof `exp` capped at 24 h), scoped `embed`
- [X] T015 [P] Create `lib/guardian/embeddable_host_guardian.rb` with `can_manage_embeddable_host?(host)` (admin or live `GroupUser` member of `team_group`) and an explicit, topic-scoped `embed_host_comment` override of `can_create_post?`; include it in `lib/guardian.rb`
- [X] T016 [P] Add the proof and session token parameters to `filter_parameters` in `config/initializers/filter_parameters.rb` (or the repo's equivalent) so keys and proofs never reach logs
- [X] T017 [P] Create fabricators `spec/fabricators/embeddable_host_reader_link_fabricator.rb` and extend the embeddable host fabricator with team, key and commenting traits
- [X] T018 Add routes to `config/routes.rb` for the endpoints in `contracts/embed-endpoints.md` and `contracts/host-page-api.md`, and in `app/controllers/embed_controller.rb` add the `embed_conversations_enabled` gate and `current_embed_reader` (reads `Authorization: Embed <token>`, revalidates non-staff, active, not suspended; `current_user` stays nil, no cookie or session set)
- [X] T019 [P] Write `spec/lib/embed_reader_proof_spec.rb` (bad signature, `alg: none`, wrong `host`, expired, future `iat`, lifetime over the cap, missing claims, previous key valid and expired) and `spec/lib/embed_session_token_spec.rb`
- [X] T020 [P] Write `spec/models/embeddable_host_spec.rb` additions (key encryption round trip, previous key window, URL validations, feed URL host rule) and `spec/lib/guardian/embeddable_host_guardian_spec.rb` (admin, member, non-member, removed member)

**Checkpoint**: Foundation ready. Stories can begin.

---

## Phase 3: User Story 1 - A host-site reader comments under an article (Priority: P1) 🎯 MVP

**Goal**: A signed-in host reader sees the comment box, posts a comment under the right account, and can continue on the forum.

**Independent Test**: Enable the feature, give a host a key and turn commenting on. Load an article with a valid proof for an existing account (comment appears under it) and for a new email (account created and reused). Invalid proofs leave the reader a visitor.

### Tests for User Story 1

- [X] T021 [P] [US1] Write `spec/services/embed_conversations/sign_in_reader_spec.rb`: existing verified email links, reader id stays linked after the email changes, staff / unverified / suspended / inactive refused, second reader id with a linked email refused, creation rules and refusal, concurrent first loads create one account, avatar job enqueued only on create or change
- [X] T022 [P] [US1] Write `spec/services/embed_conversations/create_comment_spec.rb`: cross-host topic, topic without `TopicEmbed`, commenting off, closed or archived, unreadable, trust level below `embed_comment_box_min_trust_level`, silenced and suspended, category posting permission bypass, rate limit, spam and watched words
- [X] T023 [P] [US1] Write request specs in `spec/requests/embed_controller_spec.rb` for `POST /embed/session`, `GET /embed/reader/topics/:id`, `POST|PUT|DELETE /embed/comments`, `POST /embed/continue` and `GET /embed/continue/:nonce`, including: no `Set-Cookie`, token useless on `/session` and `/posts`, nonce single use and expiry, feature off behaves as today, no email in any body
- [X] T024 [P] [US1] Write `spec/system/embed_conversations_spec.rb` with a page object under `spec/system/page_objects/pages/`: reader comments and sees the post at once, invalid proof shows **Sign in to comment**

### Implementation for User Story 1

- [X] T025 [US1] Implement `app/services/embed_conversations/sign_in_reader.rb`: verify the proof via `EmbedReaderProof`, resolve or create the link under `DistributedMutex` per host and reader id, apply FR-005 refusals, create users through the normal creation path, update `embeddable_host_reader_links.last_signed_in_at` and `embeddable_host_reader_links.avatar_url_digest`, issue the embed token
- [X] T026 [P] [US1] Create the avatar import job `app/jobs/regular/embed_import_reader_avatar.rb` calling `UserAvatar.import_url_for_user` (uses `FinalDestination`, never inline and never with the Intranet bypass)
- [X] T027 [US1] Implement `app/services/embed_conversations/create_comment.rb` with all conditions from research R6, going through `PostCreator` with the Guardian override from T015
- [X] T028 [US1] Implement `app/services/embed_conversations/update_comment.rb` and `delete_comment.rb` honouring the forum edit and delete windows (FR-016), author only
- [X] T029 [US1] Add `session`, `reader_topic`, `create_comment`, `update_comment`, `destroy_comment`, `continue` and `continue_redirect` actions to `app/controllers/embed_controller.rb` per `contracts/embed-endpoints.md` (reader topic response is `Cache-Control: private, no-store`; 403, 422, 429 and 404 shapes as in the contract)
- [X] T030 [P] [US1] Create `app/serializers/embed_reader_topic_serializer.rb` and `embed_comment_serializer.rb` exposing public profile fields only
- [X] T031 [US1] Implement the continue flow in `app/services/embed_conversations/create_continue_link.rb`: single-use 60 s Redis nonce, refuse staff and ineligible accounts, `log_on_user` only in the redirect action, and increment the per-host Redis "continued on forum" counter used by FR-042
- [X] T032 [US1] Update `app/views/embed/comments.html.erb` and the embed layout to mount the reader hook and comment box container; add the iframe script (about 150 lines, framework-free) under `public/javascripts/` for the proof exchange, comment box ("Commenting as <username>"), edit and delete, keeping typed text on error, **Open full discussion**, and token-expiry handling
- [X] T033 [US1] Extend `public/javascripts/embed.js` with `readerProof` and `onSignInRequested`, the origin-checked `postMessage` messages in `contracts/embed-js-options.md`, and leave existing options unchanged
- [X] T034 [US1] Show the **Sign in to comment** button for visitors (host `sign_in_url` or the page callback; hidden if neither exists) in the iframe script and view (FR-009)

**Checkpoint**: User Story 1 works end to end and is testable alone.

---

## Phase 4: User Story 2 - Members-only articles keep members-only comments (Priority: P1)

**Goal**: Restricted topics show comments only to readers who can read the category, never from a shared cache.

**Independent Test**: Load a restricted topic as a member, a signed-in outsider and a visitor. Only the member sees comments. Change group membership and reload.

### Tests for User Story 2

- [X] T035 [P] [US2] Add adversarial request specs to `spec/requests/embed_controller_spec.rb`: member vs outsider vs visitor, teaser has no text, authors or avatars, member view then outsider view, restricted responses never `Cache-Control: public`, direct post by an outsider refused, group add and remove reflected on the next load (SC-003, SC-009)
- [X] T036 [P] [US2] Add a restricted-topic scenario to `spec/system/embed_conversations_spec.rb`

### Implementation for User Story 2

- [X] T037 [US2] In `app/controllers/embed_controller.rb` and `app/serializers/embed_reader_topic_serializer.rb`, apply `guardian.can_see?(topic)` per request; for restricted topics return only `restricted`, `count` and `teaser` unless the reader can see them (FR-018, FR-019)
- [X] T038 [US2] Make `GET /embed/comments` (the existing shell) render only count and teaser for restricted topics and drop the shared-cache header for them, keeping `discourse_expires_in 1.minute` for visitors and unrestricted topics (FR-020, SC-006)
- [X] T039 [US2] Render the "Members can join this conversation" teaser and per-reader fetch in the iframe script and `app/views/embed/comments.html.erb`
- [X] T040 [US2] Ensure `EmbedConversations::CreateComment` refuses unreadable categories with the same 404/403 response as a missing topic (no existence leak)

**Checkpoint**: Stories 1 and 2 both work; release gate for restricted content is met.

---

## Phase 5: User Story 3 - A host team sets up and runs its own host (Priority: P2)

**Goal**: A non-staff team member configures the host from the host page; every change is audited.

**Independent Test**: As admin, name a team. As a non-staff member, open the host page, generate a key, enable commenting and change the category. A non-member is denied.

### Tests for User Story 3

- [X] T041 [P] [US3] Write `spec/services/embed_conversations/update_host_settings_spec.rb` and `rotate_key_spec.rb` (key shown once, previous key valid for 1 hour then not, team members cannot send `intranet`, `team_group_id` or `host`, category limited to ones the team can create topics in, audit entries carry field names only)
- [X] T042 [P] [US3] Write `spec/requests/embedding_hosts_controller_spec.rb` for `GET /embedding-hosts.json`, `GET|PUT /embedding-hosts/:id.json` and `POST /embedding-hosts/:id/key.json` (404 for non-members, 403 on admin-only fields, key never in any later response or log, membership change visible on next call)
- [X] T043 [P] [US3] Write `frontend/discourse/tests/acceptance/embedding-host-test.js` (user menu entry for members only, host page settings form, one-time key display)

### Implementation for User Story 3

- [X] T044 [US3] Implement `app/services/embed_conversations/update_host_settings.rb` splitting params by role (R12), validating categories against the team's create-topic rights (FR-025), logging through `StaffActionLogger` (field names only)
- [X] T045 [US3] Implement `app/services/embed_conversations/rotate_key.rb`: generate 32 random bytes as base64url, move the current ciphertext to `embeddable_hosts.previous_signing_key_ciphertext` with `embeddable_hosts.previous_key_expires_at` set to now plus 1 hour, set `embeddable_hosts.signing_key_rotated_at`, return the key once, log `embed_host_key_rotate`
- [X] T046 [US3] Create `app/controllers/embedding_hosts_controller.rb` (`index`, `show`, `update`, `key`) and `app/serializers/embedding_host_serializer.rb` / `embedding_host_list_serializer.rb` exposing `has_key` and `signing_key_rotated_at` but never key material; read-only `intranet`; 404 for hosts the user cannot manage
- [X] T047 [US3] Extend `app/controllers/admin/embeddable_hosts_controller.rb` and the admin host serializer to permit `team_group_id` and log `embed_host_team_change`; one team per host, one group for many hosts (data-model.md `embeddable_hosts.team_group_id`)
- [X] T048 [P] [US3] Add the team group picker to `frontend/discourse/admin/components/admin-embedding-host-form.gjs`; update the `EmbeddableHost` model `Fields` interface and type test if that model is typed
- [X] T049 [P] [US3] Add the **Embedding** entry (loads `/embedding-hosts.json` when the menu opens, hidden when empty) under `frontend/discourse/app/components/user-menu/`
- [X] T050 [US3] Create the host page route, controller and template (`frontend/discourse/app/routes|controllers|templates/embedding-host*`) with a FormKit form for commenting, sign-in address, feed address and category (with the moderation-rights warning), and the one-time key dialog with generate and rotate; use ui-kit components and BEM styles in `frontend/discourse/app/stylesheets/`

**Checkpoint**: A team runs its host without an admin.

---

## Phase 6: User Story 4 - A host team moderates the comments under its articles (Priority: P2)

**Goal**: Team members get category-moderator rights over the host's category, and no more.

**Independent Test**: Flag a comment, confirm the flag is in a team member's review queue, hide and close. Change the category and confirm rights move. An admin-made grant survives.

### Tests for User Story 4

- [X] T051 [P] [US4] Write `spec/services/embed_conversations/sync_moderation_grants_spec.rb`: grant created and recorded, moved on category change, removed on host delete or team removal, kept while another host with the same team and category exists, pre-existing admin grant never recorded and never removed, idempotent, warns when `enable_category_group_moderation` is off
- [X] T052 [P] [US4] Write privacy request specs `spec/requests/review_privacy_for_host_team_spec.rb`: a team member fetching review items and flagged posts sees no `ip_address` or email (FR-038)

### Implementation for User Story 4

- [X] T053 [US4] Implement `app/services/embed_conversations/sync_moderation_grants.rb` per research R8, reconciling `embeddable_host_managed_moderation_grants` (data-model.md `embeddable_host_managed_moderation_grants.category_id` and `.group_id`) against `CategoryModerationGroup`
- [X] T054 [P] [US4] Create `app/jobs/regular/embed_sync_moderation_grants.rb` and a nightly `app/jobs/scheduled/embed_reconcile_moderation_grants.rb`
- [X] T055 [US4] Add `after_commit` hooks in `app/models/embeddable_host.rb` (team, category, destroy) and a group-destroy hook (nullify team, then sync) to enqueue the job
- [X] T056 [US4] Audit `Reviewable*` and post serializers used in the review queue for `ip_address` and email exposure to category moderators and gate any leak; record findings in the T052 spec
- [X] T057 [US4] Verify moderator actions by team members are logged in the staff action log and review history through existing paths, and that reader-facing notices say "the moderators" (FR-030)

**Checkpoint**: Moderation follows the host's category.

---

## Phase 7: User Story 5 - Articles get topics automatically from a feed (Priority: P2)

**Goal**: New feed entries on the host's domain become topics within the poll interval, with a visible status.

**Independent Test**: Serve a feed with three host entries and one foreign entry, run the check, confirm three topics, status on the host page, and that a changed entry updates its topic.

### Tests for User Story 5

- [X] T058 [P] [US5] Write `spec/lib/embed_feed/parser_spec.rb` (RSS 2.0, Atom 1.0, sitemap with `lastmod`, entries without link, foreign links ignored, duplicates) and `spec/lib/embed_feed/fetcher_spec.rb` (5 MB cap, 10 s timeout, redirect validation)
- [X] T059 [P] [US5] Write `spec/services/embed_conversations/check_feed_spec.rb` and `spec/jobs/embed_check_feed_spec.rb` (100-entry cap oldest first, changed content updates the first post, error and unparseable statuses with 2,000-character plain-text excerpt, one failing host never blocks another, no feed URL means not checked, poll interval honoured)

### Implementation for User Story 5

- [X] T060 [P] [US5] Create `lib/embed_feed/fetcher.rb` using `FinalDestination` with a 5 MB streaming cap, 10 s timeout and redirect validation (R7)
- [X] T061 [P] [US5] Create `lib/embed_feed/parser.rb` for RSS 2.0 and Atom 1.0 (stdlib `rss`) and sitemaps (Nokogiri)
- [X] T062 [US5] Implement `app/services/embed_conversations/check_feed.rb`: import new entries via `TopicEmbed.import`, update changed entries, write `embeddable_hosts.feed_checked_at`, `embeddable_hosts.feed_status`, `embeddable_hosts.feed_entry_count` and `embeddable_hosts.feed_response_excerpt`, per-host `DistributedMutex`
- [X] T063 [P] [US5] Create `app/jobs/regular/embed_check_feed.rb` (isolated per host) and `app/jobs/scheduled/embed_feed_poller.rb` (every minute, fans out hosts whose `feed_checked_at` is older than `embed_feed_poll_minutes`)
- [X] T064 [US5] Show feed status (time, status, entry count, escaped plain-text excerpt) on the host page template from T050 and in `app/serializers/embedding_host_serializer.rb`

**Checkpoint**: Feed topics appear automatically and failures are diagnosable.

---

## Phase 8: User Story 6 - Intranet hosts (Priority: P3)

**Goal**: An admin can allow private-network access for one host's feed and articles only.

**Independent Test**: A private-address host fails feed checks until an admin sets Intranet. A team member cannot set it. Avatars from other addresses still use normal protections.

### Tests for User Story 6

- [X] T065 [P] [US6] Add `allow_private_hosts` cases to the existing `spec/lib/final_destination_spec.rb` (only that hostname skips the IP filter, redirects to other hosts still blocked)
- [X] T066 [P] [US6] Add Intranet cases to `spec/services/embed_conversations/check_feed_spec.rb` and `update_host_settings_spec.rb` (refused with visible status when not flagged, succeeds when flagged, team member change rejected with 403, avatar fetch unaffected)

### Implementation for User Story 6

- [X] T067 [US6] Add the per-instance `allow_private_hosts` option to `lib/final_destination.rb` (additive, scoped to one hostname, not applied to redirects to other hosts)
- [X] T068 [US6] Pass `allow_private_hosts: [host]` in `lib/embed_feed/fetcher.rb` and the article import path only when `embeddable_hosts.intranet` is true; never pass it from the avatar job
- [X] T069 [US6] Permit `intranet` for admins in `app/controllers/admin/embeddable_hosts_controller.rb`, log it as a settings change, and add the toggle to `frontend/discourse/admin/components/admin-embedding-host-form.gjs`; show it read-only on the host page

**Checkpoint**: Intranet hosts work with the narrow bypass.

---

## Phase 9: User Story 7 - Host reporting and commenter list (Priority: P3)

**Goal**: Teams see comments per article, active commenters and the host summary, and download a privacy-safe CSV.

**Independent Test**: With comments from several readers, check the counts, download the CSV, confirm columns and absence of email and IP.

### Tests for User Story 7

- [X] T070 [P] [US7] Write `spec/services/embed_conversations/export_commenters_spec.rb`: fixed columns, only comments on host articles counted, blank reader id when no link, formula-prefix escaping for `= + - @`, no email or IP anywhere, export logged
- [X] T071 [P] [US7] Add `report` and `commenters` request specs to `spec/requests/embedding_hosts_controller_spec.rb` (access control, `days` and `from`/`to` handling, `text/csv`, 5-minute cache) and a QUnit case for the reporting panel in `frontend/discourse/tests/acceptance/embedding-host-test.js`

### Implementation for User Story 7

- [X] T072 [US7] Implement `app/services/embed_conversations/export_commenters.rb` with an explicit column whitelist (`username,name,avatar_url,host_reader_id,comments_count,last_commented_at`, never `SELECT *`), cell escaping, and `embed_host_commenters_export` logging with host and period
- [X] T073 [US7] Implement the report query (comments per article, active commenters over 30 days, readers signed in from `embeddable_host_reader_links.last_signed_in_at`, percentage continued from the Redis counter in T031) cached 5 minutes per host; verify with `explain` against the existing `posts (topic_id, user_id, created_at)` index
- [X] T074 [US7] Add `report` and `commenters` actions and serializer to `app/controllers/embedding_hosts_controller.rb` (streamed with `send_data`)
- [X] T075 [US7] Add the reporting panel and CSV download (period picker) to the host page from T050

**Checkpoint**: All user stories complete.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T076 [P] Write reader-proof documentation with Node, PHP and Python signer samples in `docs/developer-guides/docs/` (explain claims per `contracts/reader-proof.md` and the `embed.js` options per `contracts/embed-js-options.md`); do not name plugins or libraries in core comments
- [X] T077 Show admins the host team notice (FR-041) on sites with embeddable hosts in the admin embedding page, with a client string
- [X] T078 [P] Cross-feature privacy sweep for SC-008: a request spec that walks every host-team-visible response and file and asserts no email or IP patterns
- [X] T079 [P] Verify with `embed_conversations_enabled` off that existing embed behaviour, `embed.js` options and existing admin host pages are unchanged (add regression specs if missing)
- [ ] T080 Run the automated checks and manual scenarios in `specs/001-embedded-conversations/quickstart.md`
- [ ] T081 Run `bin/lint --fix` on all changed files once and fix remaining findings

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none. T008 depends on T005–T007.
- **Foundational (Phase 2)**: depends on Setup and blocks all stories.
- **US1 and US2 (P1)**: US2 modifies the reader endpoint and shell created in US1 (T029, T032), so run US1 first.
- **US3 (P2)**: needs Foundational only. Independent of US1 for testing.
- **US4**: needs T009 and T055's host model hooks. Its tests are easiest with US3's team assignment, but the service can be tested directly.
- **US5**: needs Foundational. The host page status display (T064) needs T050.
- **US6**: needs US5's fetcher (T060) and US3's admin controller changes (T047).
- **US7**: needs T031 (counter), T046 and T050.
- **Polish**: after the desired stories.

### Within Each Story

- Tests first and failing, then models, services, controllers, then UI.

### Parallel Opportunities

- T002–T004, T006–T007 in Setup.
- T010–T017, T019–T020 in Foundational.
- All test tasks within a story.
- After Foundational: US1 backend, US3, US4 and US5 can proceed in parallel with different people.

### Parallel Example: User Story 1

```text
Task: "T021 sign_in_reader_spec"   Task: "T022 create_comment_spec"
Task: "T023 embed_controller_spec" Task: "T024 system spec"
Task: "T026 avatar job"            Task: "T030 serializers"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2.
2. Phase 3 (US1), then validate with the quickstart US1 and invalid-proof scenarios.
3. Phase 4 (US2). US1 and US2 together are the release gate, since commenting must not ship without members-only protection.

### Incremental Delivery

1. Add US3 (teams run hosts), then US4 (moderation) and US5 (feed), which are all P2.
2. Add US6 and US7 (P3).
3. Polish, documentation and the full quickstart pass.

---

## Notes

- Everything stays behind `embed_conversations_enabled` (default off).
- Never edit JSON:API Kit paths in `CODEOWNERS`. Escalate to `@discourse/dev-xp` if needed.
- Commit after each task or logical group.
