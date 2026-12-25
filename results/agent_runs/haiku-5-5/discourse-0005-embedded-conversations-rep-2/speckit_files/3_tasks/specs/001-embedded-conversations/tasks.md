# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan lists the spec files to create (`spec/requests`, `spec/services`, `spec/jobs`, `spec/system`, `frontend/discourse/tests`) and quickstart.md defines the automated checks. Test tasks are listed before the implementation they cover within each story.

**Organization**: Tasks are grouped by user story (spec.md priorities: US1–US3 P1, US4–US6 P2, US7–US8 P3) so each story can be built and tested on its own.

**Field citations**: Each constrained field is cited as `data-model.md` → `Entity.field`, where `Entity` is the table or settings group named in data-model.md. Task-specific rules only narrow or add to the canonical definition.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US8, only in user story phases
- Paths are repository-relative. New files are marked NEW; existing files are marked MODIFY.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency and test support needed by every later phase

- [ ] T001 Promote `jwt` 3.3.1 to a direct entry in `Gemfile` and update `Gemfile.lock` (MODIFY `Gemfile`, `Gemfile.lock`). The version is already locked as a transitive dependency (research R1). Flag the Gemfile change for reviewer sign-off in the PR description.
- [ ] T002 [P] Add fabricators for host reader links and host events (NEW `spec/fabricators/embed_host_reader_link_fabricator.rb`, NEW `spec/fabricators/embed_host_event_fabricator.rb`) and add team, commenting and key traits to `spec/fabricators/embeddable_host_fabricator.rb` (MODIFY)
- [ ] T003 [P] Add a reader-token test helper that signs HS256 JWTs with a given key and claim set, including expired, future-issued and over-lifetime variants (NEW `spec/support/embed_reader_token_helper.rb`). Add feed fixtures for RSS 2.0, Atom 1.0, sitemap XML with `lastmod`, an oversized body and a 101-entry feed (NEW `spec/fixtures/embed_feeds/`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, encryption, settings, models, routes, the token verifier, identity linking and the reader controller base. Every reader and host-team story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Load `.skills/discourse-migration` and add the `embeddable_hosts` columns with an index on `team_group_id` (NEW `db/migrate/<timestamp>_add_embed_conversations_columns_to_embeddable_hosts.rb`). Columns and constraints: `embeddable_hosts.team_group_id` (FK `groups`, nullable, admin-set), `embeddable_hosts.embed_comments_enabled` (boolean, default false), `embeddable_hosts.sign_in_url`, `embeddable_hosts.sign_in_key` and `embeddable_hosts.previous_sign_in_key` (encrypted text), `embeddable_hosts.previous_sign_in_key_expires_at`, `embeddable_hosts.sign_in_key_generated_at`, `embeddable_hosts.feed_url`, `embeddable_hosts.feed_intranet` (boolean, default false), `embeddable_hosts.feed_checked_at`, `embeddable_hosts.feed_check_http_status`, `embeddable_hosts.feed_check_error`, `embeddable_hosts.feed_check_entry_count`, `embeddable_hosts.feed_check_imported_count`, `embeddable_hosts.feed_check_truncated` (boolean, default false), `embeddable_hosts.feed_check_excerpt` (text, team-only). Source: `data-model.md` → `embeddable_hosts.*` table under "Changed: `embeddable_hosts`". Decide the partial index on `feed_url IS NOT NULL` with `EXPLAIN` and record the result in the migration review.
- [ ] T005 Load `.skills/discourse-migration` and add nullable `topic_embeds.embeddable_host_id` with a foreign key that nullifies on delete and an index (NEW `db/migrate/<timestamp>_add_embeddable_host_id_to_topic_embeds.rb`). Source: `data-model.md` → `topic_embeds.embeddable_host_id`.
- [ ] T006 Load `.skills/discourse-migration` and create `embed_host_reader_links` (NEW `db/migrate/<timestamp>_create_embed_host_reader_links.rb`). Columns and constraints: `embed_host_reader_links.embeddable_host_id` (FK, not null), `embed_host_reader_links.user_id` (FK `users`, not null, no `ON DELETE CASCADE`), `embed_host_reader_links.reader_identifier` (string 255, not null), `embed_host_reader_links.last_avatar_url` (string 2048, nullable), `embed_host_reader_links.created_at`, `embed_host_reader_links.updated_at`. Unique indexes on (`embed_host_reader_links.embeddable_host_id`, `embed_host_reader_links.reader_identifier`) and (`embed_host_reader_links.embeddable_host_id`, `embed_host_reader_links.user_id`). Source: `data-model.md` → "New: `embed_host_reader_links`".
- [ ] T007 Load `.skills/discourse-migration` and create `embed_host_events` (NEW `db/migrate/<timestamp>_create_embed_host_events.rb`). Columns: `embed_host_events.embeddable_host_id` (FK, not null), `embed_host_events.kind` (string 64, not null), `embed_host_events.details` (jsonb, nullable), `embed_host_events.created_at`. Index on (`embed_host_events.embeddable_host_id`, `embed_host_events.created_at`). Source: `data-model.md` → "New: `embed_host_events`".
- [ ] T008 Configure attribute encryption for `embeddable_hosts.sign_in_key` and `embeddable_hosts.previous_sign_in_key` with keys derived from `GlobalSetting.safe_secret_key_base` and a dedicated salt (NEW `config/initializers/embed_conversations_encryption.rb`). Verify the Rails 8.1 `encrypts` API works in this app and with the `GlobalSetting` load order, then record the result in `research.md` under "Open verification" item 1. Source: `data-model.md` → `embeddable_hosts.sign_in_key`, `embeddable_hosts.previous_sign_in_key`; research R2.
- [ ] T009 Add the five settings in the `embedding` area (MODIFY `config/site_settings.yml`): `embed_conversations_enabled` (bool, default false, client exposed), `embed_conversations_reader_token_max_age_hours` (integer, default 24, min 1, max 168), `embed_conversations_feed_check_interval_minutes` (integer, default 15, min 5), `embed_conversations_comment_min_trust_level` (trust level, default 0), `embed_conversations_allow_intranet_hosts` (bool, default false). Source: `data-model.md` → `Site settings.embed_conversations_enabled`, `Site settings.embed_conversations_reader_token_max_age_hours`, `Site settings.embed_conversations_feed_check_interval_minutes`, `Site settings.embed_conversations_comment_min_trust_level`, `Site settings.embed_conversations_allow_intranet_hosts`. Follow `.skills/discourse-site-settings`.
- [ ] T010 [P] Add setting names and descriptions in sentence case (MODIFY `config/locales/server.en.yml`) for the five settings from the previous task
- [ ] T011 Add `EmbeddableHost` associations and encryption (MODIFY `app/models/embeddable_host.rb`): `belongs_to :team_group` (Group), `encrypts :sign_in_key` and `encrypts :previous_sign_in_key`, with serialization excluded from `as_json` and serializers. Citations: `data-model.md` → `embeddable_hosts.team_group_id`, `embeddable_hosts.sign_in_key`, `embeddable_hosts.previous_sign_in_key`.
- [ ] T012 Add `EmbeddableHost` validations (MODIFY `app/models/embeddable_host.rb`): `embeddable_hosts.sign_in_url` must be `https://`, or `http://` on the host itself; `embeddable_hosts.feed_url` must be `http` or `https`; `embeddable_hosts.embed_comments_enabled` can be true only when `embeddable_hosts.team_group_id` is set; `embeddable_hosts.feed_intranet` may be set only when `Site settings.embed_conversations_allow_intranet_hosts` is on. Citations: `data-model.md` → "Entity rules and validation" under "Embeddable host".
- [ ] T013 [P] Spec the `EmbeddableHost` changes (MODIFY `spec/models/embeddable_host_spec.rb`): encryption round trip, the four validations above, and that the existing host matching is unchanged
- [ ] T014 [P] Create `EmbedHostReaderLink` (NEW `app/models/embed_host_reader_link.rb`) with `belongs_to` for the host and the user, length validation on `embed_host_reader_links.reader_identifier` (1 to 255) and `embed_host_reader_links.last_avatar_url` (up to 2048), and uniqueness on both pairs. Citations: `data-model.md` → `embed_host_reader_links.reader_identifier`, `embed_host_reader_links.last_avatar_url`, `embed_host_reader_links.user_id`
- [ ] T015 [P] Spec `EmbedHostReaderLink` (NEW `spec/models/embed_host_reader_link_spec.rb`), covering the two uniqueness constraints and the length bounds
- [ ] T016 [P] Create `EmbedHostEvent` (NEW `app/models/embed_host_event.rb`). Validate `embed_host_events.kind` against exactly: `link_refused_identifier_in_use`, `link_refused_account_has_other_identifier`, `link_refused_account_inactive`, `feed_check_failed`, `feed_truncated`. Reject any `embed_host_events.details` key named `email`, `ip_address` or `registration_ip_address`, so FR-033 holds. Citations: `data-model.md` → `embed_host_events.kind`, `embed_host_events.details`
- [ ] T017 [P] Spec `EmbedHostEvent` (NEW `spec/models/embed_host_event_spec.rb`): accepted kinds, rejected kinds, and rejection of address keys in details
- [ ] T018 Set `topic_embeds.embeddable_host_id` on import (MODIFY `app/models/topic_embed.rb`): resolve the host with `EmbeddableHost.record_for_url` when `TopicEmbed.import` creates or updates a topic. Citation: `data-model.md` → `topic_embeds.embeddable_host_id`. Research R6.
- [ ] T019 Add routes (MODIFY `config/routes.rb`): `/embed/reader/comments.json` (GET, POST), `/embed/reader/posts/:id.json` (PUT, DELETE), `/embed/reader/handoff.json` (POST), `/embed/reader/login` (GET), and under `/embedding/hosts`: index, show, update, `sign-in-keys` (POST), `reports/comments.json` (GET), `commenter-exports` (POST), `activity.json` (GET). Follow `contracts/embed-reader-endpoints.md` and `contracts/host-team-endpoints.md`.
- [ ] T020 Make the anonymous cache never store or serve a response to a request that carries `X-Embed-Reader-Token` (MODIFY `lib/middleware/anonymous_cache.rb`). Research R4 and the open verification item 7 in research.md. Record the check result in research.md.
- [ ] T021 [P] Spec the anonymous cache bypass (MODIFY `spec/lib/middleware/anonymous_cache_spec.rb`, or NEW if the file does not exist): header requests are neither stored nor served, and visitor requests are unchanged
- [ ] T022 Create the reader token verifier (NEW `app/services/embed_reader_token/verify.rb`, `Service::Base`). Run the seven checks in `contracts/reader-token.md` in order: header and `alg` HS256 only; signature against `embeddable_hosts.sign_in_key`, then `embeddable_hosts.previous_sign_in_key` while `embeddable_hosts.previous_sign_in_key_expires_at` is in the future; required claims; `exp > now`; `exp - iat <= Site settings.embed_conversations_reader_token_max_age_hours * 3600`; `iat <= now + 60`; `host` equals the request's embeddable host. Use the `jwt` gem with the algorithm pinned. Errors: `token_invalid`, `token_expired`, `token_key_unknown`, `token_lifetime_exceeded`, `token_host_mismatch`. Never log the token, its signature or its `email`. Citations: `data-model.md` → `embeddable_hosts.previous_sign_in_key_expires_at`, `Site settings.embed_conversations_reader_token_max_age_hours`
- [ ] T023 [P] Spec the verifier (NEW `spec/services/embed_reader_token/verify_spec.rb`): each refusal, the one-hour previous-key window in both directions, the 60-second clock-skew allowance, and the case where the feature is off
- [ ] T024 Create the identity linking core (NEW `app/services/embed_reader_link/find_or_create.rb`, `Service::Base`). Look up by (`embed_host_reader_links.embeddable_host_id`, `embed_host_reader_links.reader_identifier`). If absent, find an account by the token's email case-insensitively, with no existing link for that host, and link it. Otherwise create an account with `UserNameSuggester` from the token's name, the token's email marked verified, and link it. Never change an existing link. Citations: `data-model.md` → `embed_host_reader_links.user_id`, `embed_host_reader_links.reader_identifier`. Research: `UserNameSuggester` in `lib/user_name_suggester.rb`.
- [ ] T025 [P] Spec the linking core (NEW `spec/services/embed_reader_link/find_or_create_spec.rb`): first use creates an account, email match links to the existing account, a second use with the same `sub` returns the same account, and a changed email keeps the link
- [ ] T026 Create the reader controller base (NEW `app/controllers/embed_reader_controller.rb`). Feature gate: return 404 when `Site settings.embed_conversations_enabled` is off (FR-035). Set `Cache-Control: private, no-store` and never call `discourse_expires_in`. Do not use cookies or set `current_user`. Authenticate only with the `X-Embed-Reader-Token` header and verify it with `EmbedReaderToken::Verify`. Return `401` with `{ error, message }` on refusal. Refuse with 404 when the host's feature is off (FR-042). Decide how the header-authenticated POST interacts with CSRF, and record the decision in plan.md Design Summary 1, which relies on a custom header instead of a CSRF token.
- [ ] T027 [P] Spec the controller base (NEW `spec/requests/embed_reader_controller_spec.rb`): feature off returns 404, missing token and each 401 code, `Cache-Control` is `private, no-store`, a session cookie is ignored, and no forum login is created
- [ ] T028 [P] Add ticket and token filtering for logs (MODIFY `config/initializers/filter_parameter_logging.rb`) so the `ticket` query parameter and any reader token value are filtered. Verify that the header value is never logged (`contracts/reader-token.md` → Logging).

**Checkpoint**: Schema, settings, models, token verification, linking core and the reader controller base are in place. User stories can start.

---

## Phase 3: User Story 1 - Signed-in host reader comments under an article (Priority: P1) 🎯 MVP

**Goal**: A signed-in host reader reads the article's comments, sees "Commenting as <username>", and posts, edits and deletes their own comments in place.

**Independent Test**: With commenting on for a host that has a team, load an article with a valid reader token for a signed-in reader. Submit a comment and confirm it appears under the reader's name in the same page, with no navigation and no sign-up step.

### Tests for User Story 1

- [ ] T029 [US1] Request spec for `GET /embed/reader/comments.json` in `spec/requests/embed_reader_controller_spec.rb`: envelope and `state: open`, `reader` and `can_comment` values, posts in `post_number` order with no nesting, only the allowed author fields (no email or IP), and pagination. Contract: `contracts/embed-reader-endpoints.md`
- [ ] T030 [US1] Request spec for `POST /embed/reader/comments.json` in the same file: `201` with the post, `403 commenting_off`, `403 no_team`, `401` on host mismatch, `422` on validation, `429` with reading still available, reply permission without category topic-create permission (FR-008), and trust level below `Site settings.embed_conversations_comment_min_trust_level` (FR-009)
- [ ] T031 [P] [US1] Spec `EmbedReaderComment::List` (NEW `spec/services/embed_reader_comment/list_spec.rb`): host state for `host_disabled`, `no_team`, `commenting_off` and `open`, plus `can_comment` reasons

### Implementation for User Story 1

- [ ] T032 [P] [US1] Create the comment serializer (NEW `app/serializers/embed_reader_comment_serializer.rb`) with `username`, `name`, `avatar_template`, `trust_level`, `badges`, `cooked`, `awaiting_review`, `can_edit` and `can_delete`. No other account field may appear (FR-040).
- [ ] T033 [US1] Create `EmbedReaderComment::List` (NEW `app/services/embed_reader_comment/list.rb`, `Service::Base`). Compute the host state (`host_disabled`, `no_team`, `commenting_off`, `open`), build the `TopicView` with `Guardian.new(linked_user)`, exclude hidden and deleted posts as the visitor view does, and compute `can_comment`. The `members_only` branch is added in US3.
- [ ] T034 [US1] Create `EmbedReaderComment::Create` (NEW `app/services/embed_reader_comment/create.rb`, `Service::Base`) using `PostCreator` as the linked user, so length, rate-limit, spam and watched-words rules apply (FR-010). Set `awaiting_review` when the post is held. Map errors to `403 commenting_off`, `403 reply_not_allowed`, `422 validation_failed` and `429 rate_limited`. Never create the article. Citation: `data-model.md` → "Comment (existing post)".
- [ ] T035 [P] [US1] Create `EmbedReaderComment::Update` (NEW `app/services/embed_reader_comment/update.rb`) using `PostRevisor` and `EmbedReaderComment::Destroy` (NEW `app/services/embed_reader_comment/destroy.rb`) using `PostDestroyer`, both under the linked user's guardian. Refuse with `edit_window_closed` or `delete_not_allowed` as the forum rules do (FR-012).
- [ ] T036 [US1] Add the comments index and create actions to `EmbedReaderController` (MODIFY `app/controllers/embed_reader_controller.rb`). Return `201` with `{ post }` on create. Return `200` on update and `204` on delete (`CLAUDE.md` HTTP rules). Add update and destroy actions for `/embed/reader/posts/:id.json`.
- [ ] T037 [P] [US1] Add the reader session service (NEW `frontend/discourse/app/services/embed-reader-session.js`). It holds the token in memory only, attaches `X-Embed-Reader-Token` to reader requests, and drops the previous token when a new one arrives. Never write the token to `localStorage`, `sessionStorage` or cookies (`contracts/embed-reader-endpoints.md` → postMessage).
- [ ] T038 [P] [US1] Add the token receiver initializer (NEW `frontend/discourse/app/instance-initializers/embed-reader-token.js`). Listen for `{ type: "discourse-embed-reader-token", token }`, accept it only from the recorded host origin (reuse the referrer check that `prepare_embeddable` uses), and ignore other origins.
- [ ] T039 [US1] Gate the reader surface on the site setting (MODIFY `frontend/discourse/app/lib/embed-mode.js`). Without the setting the embed behaves exactly as today (FR-035).
- [ ] T040 [P] [US1] Create the reader comment list component (NEW `frontend/discourse/app/components/embed-reader/comment-list.gjs`). Render posts in order with no nesting, and use `{{}}` escaping for names and the server-cooked body. Build from ui-kit primitives.
- [ ] T041 [P] [US1] Create the comment box component (NEW `frontend/discourse/app/components/embed-reader/comment-box.gjs`) with the "Commenting as <username>" label. Clear the box on success, refresh the list from the server response (FR-011), and keep the typed text on any error. Use translatable strings in sentence case.
- [ ] T042 [P] [US1] Create the visitor sign-in control (NEW `frontend/discourse/app/components/embed-reader/sign-in-control.gjs`). "Sign in to comment" opens the host's `embeddable_hosts.sign_in_url` or calls the host's sign-in callback where one is provided (FR-006). Reuse `embed-signin-popup-callback.js` and `embed-auth-flow.js` where they fit. Citation: `data-model.md` → `embeddable_hosts.sign_in_url`.
- [ ] T043 [US1] Choose the reader or visitor view in the post component (MODIFY `frontend/discourse/app/components/post/embedded.gjs`). The visitor path stays unchanged.
- [ ] T044 [P] [US1] Add client strings for each reader error code (MODIFY `config/locales/client.en.yml`), including "Sign in again on the host site to continue." for `token_expired`, and "Commenting is turned off for this article." for `commenting_off`. Use sentence case.
- [ ] T045 [P] [US1] Integration tests (NEW `frontend/discourse/tests/integration/components/embed-reader/comment-box-test.gjs`): "Commenting as" label, clears on success, keeps text on `token_expired`, and no box when commenting is off
- [ ] T046 [P] [US1] Integration tests (NEW `frontend/discourse/tests/integration/components/embed-reader/comment-list-test.gjs`) and sign-in control test (NEW `frontend/discourse/tests/integration/components/embed-reader/sign-in-control-test.gjs`)
- [ ] T047 [P] [US1] Unit test for the session service and token receiver (NEW `frontend/discourse/tests/unit/services/embed-reader-session-test.js`): origin check, token replacement, and no storage writes
- [ ] T048 [US1] System spec (NEW `spec/system/embed_reader_comments_spec.rb`): signed-in reader posts in one step, commenting off shows no box, and a visitor sees the sign-in control. Acceptance scenarios 1, 2, 3 and 7 of US1.

**Checkpoint**: US1 works end to end for a host with a team and commenting on. Team and key setup can still be done through the model or runner until US4 lands.

---

## Phase 4: User Story 2 - One identity across the embed and the forum (Priority: P1)

**Goal**: Each host reader maps to one forum account, returning readers keep their account and avatar, refusals are recorded for the team, and "Open full discussion" signs the reader in at the top level.

**Independent Test**: Create a forum account for an email, present a reader token with that email for the first time, confirm the comment posts under the existing account, and confirm "Open full discussion" lands on the topic signed in as that account.

### Tests for User Story 2

- [ ] T049 [P] [US2] Extend the linking specs (MODIFY `spec/services/embed_reader_link/find_or_create_spec.rb`): `409 identifier_in_use`, `409 account_already_linked`, event rows written with no email or IP in `details`, and inactive accounts (US2-5)
- [ ] T050 [P] [US2] Spec the avatar update (NEW `spec/services/embed_reader_link/update_avatar_spec.rb`): avatar fetched on creation and when the URL changes, not refetched when unchanged, and rejected for non-`https` or disallowed addresses
- [ ] T051 [P] [US2] Spec the handoff ticket (NEW `spec/lib/embed_reader_handoff_spec.rb`): single use via `GETDEL`, 60-second expiry, and unknown or used tickets producing no session
- [ ] T052 [US2] Add the handoff and login request specs (MODIFY `spec/requests/embed_reader_controller_spec.rb`): `201` with `login_url`, `401`/`403` without an active link, `302` to the topic without embed parameters on a valid ticket, and `302` to the home page with no session for an invalid one

### Implementation for User Story 2

- [ ] T053 [US2] Add the refusal path to the linking service (MODIFY `app/services/embed_reader_link/find_or_create.rb`). When `sub` is linked to another account, refuse with `identifier_in_use` and record `link_refused_identifier_in_use`. When the email's account already has another identifier on this host, refuse with `account_already_linked` and record `link_refused_account_has_other_identifier`. Never change an existing link (FR-004, US2-6). Citation: `data-model.md` → `embed_host_events.kind`
- [ ] T054 [US2] Refuse commenting for an inactive or suspended linked account (MODIFY `app/services/embed_reader_comment/list.rb` and `app/services/embed_reader_comment/create.rb`). The comments stay readable, `can_comment` is false with reason `account_inactive`, and POST returns `403 account_inactive` and records `link_refused_account_inactive`. The rule is in the state table of `data-model.md` → "Reader link state".
- [ ] T055 [US2] Implement avatar sync (NEW `app/services/embed_reader_link/update_avatar.rb`, `Service::Base`). When the token's `avatar` differs from `embed_host_reader_links.last_avatar_url`, download it through `DownloadAvatarFromUrl` with `FinalDestination` validation, then store the URL (FR-005). Require `https`, at most 2,048 characters. Citation: `data-model.md` → `embed_host_reader_links.last_avatar_url`
- [ ] T056 [US2] Keep the link and existing account data when a later token has a changed name or email (MODIFY `app/services/embed_reader_link/find_or_create.rb`). The name is used only when the account has none (`contracts/reader-token.md`), and the email is never used to re-link (FR-003, US2-3).
- [ ] T057 [US2] Clear links when a reader's account is deleted or anonymised (MODIFY `app/models/user.rb` or the existing destroy and anonymise hooks, found via `UserDestroyer` and `UserAnonymizer`). Record the result in research.md under "Open verification" item 6. The next valid token links anew, and no previous content is reattached (edge case). Citation: `data-model.md` → "Host reader link" state `cleared`.
- [ ] T058 [US2] Verify the forum login helper used after a verified external sign-in, and record its name and call path in research.md under "Open verification" item 4 (research R7)
- [ ] T059 [US2] Create the single-use handoff store (NEW `lib/embed_reader_handoff.rb`). Store a random key in Redis with a 60-second TTL, read and delete it with `GETDEL`, and keep the token out of URLs (research R7)
- [ ] T060 [US2] Add the handoff action (MODIFY `app/controllers/embed_reader_controller.rb`): `POST /embed/reader/handoff.json` returns `201` with `login_url` and requires a valid token and an active linked account
- [ ] T061 [US2] Add the login exchange action (MODIFY `app/controllers/embed_reader_controller.rb`): `GET /embed/reader/login` takes the ticket, exchanges it with the helper verified above, and redirects to `/t/...` without embed parameters. It never creates a session from the embed.
- [ ] T062 [P] [US2] Add the "Open full discussion" control (NEW `frontend/discourse/app/components/embed-reader/open-discussion.gjs`). It requests the handoff and opens `login_url` in a new top-level tab.
- [ ] T063 [P] [US2] Integration test (NEW `frontend/discourse/tests/integration/components/embed-reader/open-discussion-test.gjs`) for the request and new-tab open, and the error state when the request is refused

**Checkpoint**: US2 identity behaviour holds. A returning member comments as the same account, and refusals are recorded for the team.

---

## Phase 5: User Story 3 - Members-only articles keep members-only comments (Priority: P1)

**Goal**: For a topic in a category the reader cannot see, visitors and non-members see only the count and the teaser, and no shared cache ever serves member comments to a visitor.

**Independent Test**: Put an article's topic in a category only group G can read. A member sees the comments and box. A non-member and a visitor see only the count and teaser, including after a member has loaded the same article.

### Tests for User Story 3

- [ ] T064 [US3] Request spec (MODIFY `spec/requests/embed_controller_spec.rb`): for a restricted topic, the visitor view shows the count and "Members can join this conversation", with no comment text, usernames or avatars. A visitor loaded after a member still sees only the teaser (SC-005). `EmbedController#count` behaves as before.
- [ ] T065 [P] [US3] Spec the reader list for membership (MODIFY `spec/services/embed_reader_comment/list_spec.rb`): `state: members_only` with `posts: []` and `count` set, a member sees posts, and a group change is visible on the next request (FR-016)
- [ ] T066 [P] [US3] Spec the moved-topic rule (NEW `spec/requests/embed_controller_moved_topic_spec.rb`): a public article moved into a restricted category gets the teaser on the next visitor load (US3-5)
- [ ] T067 [P] [US3] Integration test (NEW `frontend/discourse/tests/integration/components/embed-reader/members-only-teaser-test.gjs`): count and teaser text, no comment list, no comment box

### Implementation for User Story 3

- [ ] T068 [US3] Render the teaser for visitors (MODIFY `app/controllers/embed_controller.rb` and its comments view). When the topic is not visible to the visitor's guardian, render the count and "Members can join this conversation" in place of the post list and comment box (FR-014). Keep `discourse_expires_in` so the shared one-minute cache holds only restricted-safe output (FR-015).
- [ ] T069 [US3] Add the `members_only` branch to `EmbedReaderComment::List` (MODIFY `app/services/embed_reader_comment/list.rb`): when `Guardian.new(linked_user)` cannot see the topic, return `state: members_only`, `posts: []` and the count (FR-014, US3-2). Visitors without a valid token get the same view.
- [ ] T070 [US3] Confirm that reader responses are never shared-cached (MODIFY `app/controllers/embed_reader_controller.rb`): no `discourse_expires_in`, `Cache-Control: private, no-store`, and no reader data in any response that is cached (research R4)
- [ ] T071 [US3] Handle a topic moved into a restricted category (MODIFY the topic category change path, or the cache invalidation hook for the embed page, as chosen during implementation). If an anonymous cached visitor page can outlive the move, clear the cached embed comments for that topic on category change, so the teaser applies from the next load (US3-5, edge case). Record the choice in research.md.
- [ ] T072 [P] [US3] Add the members-only teaser component (NEW `frontend/discourse/app/components/embed-reader/members-only-teaser.gjs`) showing the count and "Members can join this conversation", and wire it into the comment list path (MODIFY `frontend/discourse/app/components/embed-reader/comment-list.gjs`)

**Checkpoint**: Members-only articles keep their comments private under the shared cache, and visitors cannot receive member-only data.

---

## Phase 6: User Story 4 - Host team runs its host without a forum admin (Priority: P2)

**Goal**: Admins name a host team. Team members see the host under "Embedding", rotate the key, toggle commenting, change the category and sign-in URL, and every change is logged.

**Independent Test**: As an admin, create a host and name a team. As a non-staff team member, open the host page, rotate the key, toggle commenting and change the category, and confirm the changes take effect for readers.

### Tests for User Story 4

- [ ] T073 [P] [US4] Guardian spec (NEW `spec/lib/guardian/embedding_host_guardian_spec.rb`): admin and team member can see the host, a non-member and a removed member get not found, and the guardian gives no key, feed or reader data to others (FR-018, US4-5)
- [ ] T074 [P] [US4] Service specs (NEW `spec/services/embedding_host_update/call_spec.rb`): admin-only `team_group_id`, `category_id` limited to categories the team can create topics in and read, `embed_comments_enabled` requires a team, the feed URL change clears feed status, and the staff log entry lists changed fields with no key values (FR-037)
- [ ] T075 [P] [US4] Service spec (NEW `spec/services/embedding_host_sign_in_key/generate_spec.rb`): 32-byte base64url key, the previous key moves to `embeddable_hosts.previous_sign_in_key` with `embeddable_hosts.previous_sign_in_key_expires_at` one hour out, the key is returned once, and nothing is logged with its value (FR-019, FR-041)
- [ ] T076 [P] [US4] Model spec for moderation sync (MODIFY `spec/models/embeddable_host_spec.rb`): the `CategoryModerationGroup` row exists for (category, team), is removed when the host loses its team or category, and is kept while another host still uses the same pair (FR-022)
- [ ] T077 [US4] Request spec (NEW `spec/requests/embedding_hosts_controller_spec.rb`): non-team user gets 404, team member updates settings and gets 200, a team member sending `team_group_id` gets 403, key generation returns 201 once and later shows only `present` and `created_at`, and activity is limited to team members
- [ ] T078 [P] [US4] System spec (NEW `spec/system/embedding_hosts_spec.rb`): host appears under "Embedding" for a non-staff team member, key rotation shows the new key once, commenting toggles, and the category choice is limited. Acceptance scenarios 1–4 of US4.
- [ ] T079 [P] [US4] Acceptance test (NEW `frontend/discourse/tests/acceptance/embedding-hosts-test.js`) for the user menu section and the host page
- [ ] T080 [P] [US4] Integration tests for each host section (NEW `frontend/discourse/tests/integration/components/embedding-host/sign-in-key-section-test.gjs`, NEW `frontend/discourse/tests/integration/components/embedding-host/settings-section-test.gjs`)

### Implementation for User Story 4

- [ ] T081 [P] [US4] Create the guardian (NEW `lib/guardian/embedding_host_guardian.rb`) with `can_see_embedding_host?` and `can_manage_embeddable_host?`, both true for admins and members of `embeddable_hosts.team_group_id`, checked on every request. Include it in `lib/guardian.rb` (MODIFY).
- [ ] T082 [US4] Create the host update service (NEW `app/services/embedding_host_update/call.rb`, `Service::Base`). Team-editable fields: `embed_comments_enabled`, `sign_in_url`, `feed_url`, `feed_intranet`, `category_id`. Admin-only fields: `team_group_id`, `host`, `allowed_paths`. Enforce `embeddable_hosts.category_id` (team can create and read the category), `embeddable_hosts.embed_comments_enabled` (team required), and the feed and sign-in URL rules. Log the changed fields through `StaffActionLogger`. Citations: `data-model.md` → "Entity rules and validation" under "Embeddable host"
- [ ] T083 [US4] Sync team moderation rights (MODIFY `app/models/embeddable_host.rb`). Ensure a `CategoryModerationGroup` row exists for (`embeddable_hosts.category_id`, `embeddable_hosts.team_group_id`), remove it when the host loses either value or is destroyed, and keep it while another host uses the same pair (FR-022). Depends on `enable_category_group_moderation` (research R3). Citations: `data-model.md` → `embeddable_hosts.team_group_id`, `embeddable_hosts.category_id`
- [ ] T084 [US4] Create the sign-in key service (NEW `app/services/embedding_host_sign_in_key/generate.rb`, `Service::Base`). Generate 32 random bytes, base64url-encoded. On rotation, move the current key to `embeddable_hosts.previous_sign_in_key` with `embeddable_hosts.previous_sign_in_key_expires_at = now + 1 hour`, set `embeddable_hosts.sign_in_key_generated_at`, and return the key once. Log `embeddable_host_sign_in_key_generate` or `embeddable_host_sign_in_key_rotate` with no key value (FR-037). Citations: `data-model.md` → "Sign-in key"
- [ ] T085 [US4] Add the new `UserHistory` action ids and `StaffActionLogger` methods (MODIFY `app/models/user_history.rb`, `app/services/staff_action_logger.rb`): `embeddable_host_update` with changed fields, `embeddable_host_sign_in_key_generate`, `embeddable_host_sign_in_key_rotate`, and `embeddable_host_commenter_export`. Existing ids 73–75 stay as they are.
- [ ] T086 [US4] Create the host team controller (NEW `app/controllers/embedding_hosts_controller.rb`). Actions: index (`GET /embedding/hosts.json`, hosts the user can manage), show, update (`200` with the host) and `sign-in-keys` (`POST`, `201`). Return `404` for users who cannot see the host. Use the guardian and services; keep business logic out of the controller (`CLAUDE.md` Services).
- [ ] T087 [US4] Gate team-only fields in the serializer (MODIFY `app/serializers/embeddable_host_serializer.rb`). `sign_in_key` shows only `present` and `created_at` and never the value. Add `feed_status`, `warnings` (`no_team`, `category_reply_permission_missing`, `enable_category_group_moderation_off`, `feed_intranet_disallowed_by_site`), and `activity`, visible only to team members and admins. Citation: `data-model.md` → `embeddable_hosts.sign_in_key`.
- [ ] T088 [US4] Add the activity action (MODIFY `app/controllers/embedding_hosts_controller.rb`): `GET /embedding/hosts/:id/activity.json` returns `embed_host_events` for the host, newest first, capped at 50 and paginated. It returns no staff history (FR-018).
- [ ] T089 [US4] Accept `team_group_id` in the admin controller (MODIFY `app/controllers/admin/embeddable_hosts_controller.rb`) and log the change. On destroy, run the moderation cleanup (FR-022). Admin-only, as the contract requires.
- [ ] T090 [P] [US4] Add the user menu section (NEW `frontend/discourse/app/components/user-menu/embedding-section.gjs`). It lists hosts from `GET /embedding/hosts.json` under "Embedding" and is hidden when the list is empty. Register it with the existing user menu sections (locate the registration point with grep for the existing user menu section components).
- [ ] T091 [US4] Add the host page routes and templates (NEW `frontend/discourse/app/routes/embedding.js`, NEW `frontend/discourse/app/routes/embedding-host.js`, plus templates and controllers). Use `d-page-header` and `d-page-subheader`. If a host model is added, follow `.skills/discourse-warpdrive-models`.
- [ ] T092 [P] [US4] Add the sign-in key section (NEW `frontend/discourse/app/components/embedding-host/sign-in-key-section.gjs`) with generate and rotate. Show the full key once in a `d-modal`, then only "key created at" and the previous key's expiry.
- [ ] T093 [P] [US4] Add the settings section (NEW `frontend/discourse/app/components/embedding-host/settings-section.gjs`) with FormKit for commenting, sign-in URL, intranet host, and category (offering only categories the team can create topics in). Citations: `data-model.md` → `embeddable_hosts.sign_in_url`, `embeddable_hosts.category_id`
- [ ] T094 [P] [US4] Add the host warnings list (NEW `frontend/discourse/app/components/embedding-host/warnings.gjs`) for the configuration gaps the serializer reports

**Checkpoint**: A non-staff team member runs the host on their own. Moderation rights follow the team and category.

---

## Phase 7: User Story 5 - New articles appear automatically from the article feed (Priority: P2)

**Goal**: The forum checks each host's feed on a schedule, imports new articles whose link belongs to the host, updates changed ones, and reports the last check to the team.

**Independent Test**: Set a feed URL on a host, publish a new entry whose link matches the host, wait for one check interval, and confirm a topic exists and the host page shows the check time, status and entry count.

### Tests for User Story 5

- [ ] T095 [P] [US5] Scheduler spec (NEW `spec/jobs/scheduled/check_embed_feeds_spec.rb`): enqueues only hosts with a feed whose `embeddable_hosts.feed_checked_at` plus the interval has passed, honours the 5-minute minimum, and uses `find_each`
- [ ] T096 [P] [US5] Feed check spec (NEW `spec/jobs/regular/check_embed_feed_spec.rb`): creates topics for entries whose link belongs to the host, ignores others, updates changed entries without duplicates (FR-028), stops at 5 MB and at 100 new entries with the truncated flag, treats already-imported entries as non-new, and records the failure excerpt of up to 2,000 characters (FR-029)
- [ ] T097 [P] [US5] Entry import spec (NEW `spec/jobs/regular/import_embed_feed_entry_spec.rb`): sitemap entries are fetched through `TopicEmbed.import_remote` and no duplicate topic is created when an alias already exists
- [ ] T098 [P] [US5] Parser spec (NEW `spec/lib/embed_feed/parser_spec.rb`): RSS 2.0, Atom 1.0 and sitemap `lastmod`, using the fixtures from Setup
- [ ] T099 [P] [US5] Integration test (NEW `frontend/discourse/tests/integration/components/embedding-host/feed-section-test.gjs`): the feed status block shows the time, status, entry count, and the excerpt only when the check failed

### Implementation for User Story 5

- [ ] T100 [US5] Add the scheduled job (NEW `app/jobs/scheduled/check_embed_feeds.rb`) that runs every 5 minutes, uses `find_each` over hosts with `embeddable_hosts.feed_url`, and enqueues `CheckEmbedFeed` for hosts that are due. Interval from `Site settings.embed_conversations_feed_check_interval_minutes` (minimum 5). Citations: `data-model.md` → `embeddable_hosts.feed_url`, `Site settings.embed_conversations_feed_check_interval_minutes`
- [ ] T101 [US5] Resolve the intranet gate for `FinalDestination` (MODIFY `lib/final_destination.rb`, `lib/final_destination/ssrf_detector.rb`). Add a narrow per-call option that allows private networks, set only when `embeddable_hosts.feed_intranet` and `Site settings.embed_conversations_allow_intranet_hosts` are both on. Re-validate every redirect hop unless the option is set, and check each hop against the same rule (FR-030). Record the outcome of research open verification item 3 in research.md. Citation: `data-model.md` → `embeddable_hosts.feed_intranet`
- [ ] T102 [US5] Add the feed parser (NEW `lib/embed_feed/parser.rb`). RSS 2.0 and Atom 1.0 with the `rss` gem, and sitemap XML with Nokogiri using `lastmod`. Return the link, title, date and content per entry.
- [ ] T103 [US5] Create the feed check job (NEW `app/jobs/regular/check_embed_feed.rb`). Fetch with `FinalDestination` (`validate_uri: true`, `max_redirects: 5`). Stream the body with a 5 MB cap. Keep entries whose link belongs to the host (`EmbeddableHost.record_for_url`), import up to 100 new entries with `TopicEmbed.import` (content-hash updates and aliases avoid duplicates), and write the result to `embeddable_hosts.feed_checked_at`, `embeddable_hosts.feed_check_http_status`, `embeddable_hosts.feed_check_error`, `embeddable_hosts.feed_check_entry_count`, `embeddable_hosts.feed_check_imported_count`, `embeddable_hosts.feed_check_truncated`, and `embeddable_hosts.feed_check_excerpt` (first 2,000 characters, on failure only). Record `feed_check_failed` and `feed_truncated` events. Citations: `data-model.md` → "Changed: `embeddable_hosts`" feed rows, "Feed check state"
- [ ] T104 [US5] Create the per-entry import job (NEW `app/jobs/regular/import_embed_feed_entry.rb`) for sitemap entries, using `TopicEmbed.import_remote`, so the check stays bounded
- [ ] T105 [P] [US5] Add the feed section (NEW `frontend/discourse/app/components/embedding-host/feed-section.gjs`). FormKit for the feed URL and intranet toggle, plus the last-check block: time, HTTP status or failure, entry count, truncation notice, and the team-only excerpt. Citation: `data-model.md` → `embeddable_hosts.feed_check_excerpt`

**Checkpoint**: Feed-based topic creation works on its own, within one check interval, with the intranet gate enforced.

---

## Phase 8: User Story 6 - Host team moderates comments under its articles (Priority: P2)

**Goal**: Team members moderate their host's category with the same tools as a category moderator, with no action outside the category, no read widening, and no email or IP visible to them.

**Independent Test**: As a team member, flag a comment under an article of the host, confirm the flag is in the review queue, then hide the comment and close the topic, without forum staff involvement.

### Tests for User Story 6

- [ ] T106 [P] [US6] Read-access audit spec (NEW `spec/lib/guardian/embedding_host_moderation_read_access_spec.rb`): a team member cannot see posts in a restricted category they cannot read, through review queue, topic lists and post filters, including `filter_visible_posts_without_topic_check` (SC-005, research R3 risk 1)
- [ ] T107 [US6] Extend the audit spec (MODIFY `spec/lib/guardian/embedding_host_moderation_read_access_spec.rb`): a moderation action on a topic outside the team's category is refused (US6-3)
- [ ] T108 [P] [US6] System spec (NEW `spec/system/embedding_host_moderation_spec.rb`): flag shows in the review queue, hide and close are visible to readers on next load, and the actions appear in the staff action log (US6-1, 2, 4)

### Implementation for User Story 6

- [ ] T109 [US6] Enumerate callers of `filter_visible_posts_without_topic_check` and `moderated_category_ids`, and confirm each applies topic read access. Record the list and the result in research.md under "Open verification" item 2. Citations: research R3.
- [ ] T110 [US6] Close the read path (MODIFY `lib/guardian/post_guardian.rb`). `filter_visible_posts_without_topic_check` must not return posts from moderated topics the guardian cannot read, or the callers found above must be fixed to apply topic read access (research R3 risk 1; spec assumption on moderation rights)
- [ ] T111 [P] [US6] Verify that the existing moderation actions (flag review, hide, delete, close, pin, unlist) use the category moderator paths for team members (MODIFY the guardian spec only if a gap is found), and that their staff action log and review history entries are written (FR-025)
- [ ] T112 [US6] Check that reader-facing moderation notices say "the moderators" and never name the team (FR-024). Update strings in `config/locales/server.en.yml` if any name the team.
- [ ] T113 [US6] Hide email and IP from team members in moderation views (MODIFY the serializers or guardian checks used by the review queue and user cards that group moderators reach). Add a spec that a team member never receives `email` or IP fields through moderation tools (FR-033, SC-008).
- [ ] T114 [US6] Add the spec for team rights removal on host loss or sharing (MODIFY `spec/models/embeddable_host_spec.rb`): rights move when the category changes, the old category is cleaned up unless another host still uses it, and two hosts sharing a team and category keep rights while one remains (FR-022, edge cases)

**Checkpoint**: Team moderation works inside the host's category and cannot widen read access.

---

## Phase 9: User Story 7 - Host reporting and commenter list (Priority: P3)

**Goal**: The host page shows comments per article and active commenters for 30 days, and the team can download a privacy-safe commenter CSV for a period of up to one year.

**Independent Test**: Create comments from three readers in a chosen period, download the CSV, and confirm it has one row per commenter with comment count and last comment time, and no email or IP columns.

### Tests for User Story 7

- [ ] T115 [P] [US7] Service spec (NEW `spec/services/embedding_host_export_commenters/call_spec.rb`): one row per reader in the period, `comments_count` and `last_commented_at` correct, no email or IP columns, readers who commented only on another host are absent (US7-4), and the period is capped at 366 days
- [ ] T116 [P] [US7] Request spec (NEW `spec/requests/embedding_hosts_reports_spec.rb`): `reports/comments.json` returns the 30-day counts in the site time zone, `commenter-exports` returns `201` with `status: queued`, and the export is logged as `embeddable_host_commenter_export` (FR-034)
- [ ] T117 [P] [US7] Integration test (NEW `frontend/discourse/tests/integration/components/embedding-host/reporting-section-test.gjs`): per-article counts, active commenter count, and the date-range export form

### Implementation for User Story 7

- [ ] T118 [US7] Backfill `topic_embeds.embeddable_host_id` after deploy (NEW `db/post_migrate/<timestamp>_backfill_topic_embeds_embeddable_host_id.rb`). Load `.skills/discourse-migration`. Resolve each existing embed with `EmbeddableHost.record_for_url`, using `find_each` or `in_batches`. Citation: `data-model.md` → `topic_embeds.embeddable_host_id`; research R6.
- [ ] T119 [US7] Create the reporting service (NEW `app/services/embedding_host_report/comments.rb`, `Service::Base`). Compute comments per article and active commenters for a given number of days (default 30, max 366) from `posts` joined to `topic_embeds.embeddable_host_id`, in the site time zone (FR-031).
- [ ] T120 [US7] Add the reports action (MODIFY `app/controllers/embedding_hosts_controller.rb`): `GET /embedding/hosts/:id/reports/comments.json`, with the query parameter `days` capped at 366
- [ ] T121 [US7] Record the admin user export column list in research.md under "Open verification" item 5. Then create the commenter export service (NEW `app/services/embedding_host_export_commenters/call.rb`, `Service::Base`). Use the identity and activity columns from that list, minus any email and IP fields, plus `comments_count` and `last_commented_at`. Restrict to the host's articles and the chosen period, and join `embed_host_reader_links` for readers. Citations: `data-model.md` → "Commenter list"; `contracts/host-team-endpoints.md` → CSV
- [ ] T122 [US7] Add the export action (MODIFY `app/controllers/embedding_hosts_controller.rb`): `POST /embedding/hosts/:id/commenter-exports` queues the export through `ExportCsvFile` and returns `201` with `{ export: { id, status } }`. Log the download as `embeddable_host_commenter_export` with the period and the host (FR-034). Maximum period: 366 days.
- [ ] T123 [P] [US7] Add the reporting section (NEW `frontend/discourse/app/components/embedding-host/reporting-section.gjs`): comments per article, active commenters for 30 days, and a FormKit date-range form to start the export

**Checkpoint**: Reporting and the commenter export work, with no email or IP in any team view.

---

## Phase 10: User Story 8 - Admin rollout and configuration (Priority: P3)

**Goal**: Admins enable the feature safely, see the rollout notice, and get clear validation. With the feature off nothing changes.

**Independent Test**: With the feature off, confirm embeds behave as today. Turn it on, confirm the notice appears on a site with embeddable hosts, and confirm a host without a team is unchanged.

### Tests for User Story 8

- [ ] T124 [P] [US8] Feature-off request spec (NEW `spec/requests/embed_feature_off_spec.rb`): reader endpoints return 404, host team endpoints return 404, the embed behaves as a visitor, a token is ignored, and a host without a team is unchanged (US8-1, US8-2, FR-035, FR-038)
- [ ] T125 [P] [US8] Settings spec (NEW `spec/lib/embed_conversations_settings_spec.rb`): max age 169 and feed interval 4 are rejected, valid bounds are accepted, and enabling the feature without `enable_category_group_moderation` is rejected with the explanation (US8-4, research R3)
- [ ] T126 [P] [US8] Problem check spec (NEW `spec/models/problem_check/embed_hosts_without_team_spec.rb`): the notice appears only when the feature is on and a host has no team (US8-3)

### Implementation for User Story 8

- [ ] T127 [US8] Add the enablement precondition (MODIFY `config/site_settings.yml`, plus a validator in the existing validator pattern). Turning on `embed_conversations_enabled` requires `enable_category_group_moderation`, and the message explains what that setting changes for all categories (research R3). Citation: `data-model.md` → `Site settings.embed_conversations_enabled`
- [ ] T128 [US8] Create the admin notice (NEW `app/models/problem_check/embed_hosts_without_team.rb`, registered with `ProblemCheck`). Show it on sites with embeddable hosts and no team while the feature is on, pointing to the host team setting (FR-039).
- [ ] T129 [P] [US8] Add the admin help text (MODIFY `config/locales/server.en.yml`) that rotating `secret_key_base` makes stored sign-in keys unreadable, and that the team must generate a new key (plan Risk 3, research R2)
- [ ] T130 [P] [US8] Add the operator runbook section for `secret_key_base` rotation and key recovery (NEW or MODIFY under `docs/developer-guides/docs/` at the location the team chooses). Keep it to the procedure and the consequence.

**Checkpoint**: Rollout is safe, validated and reversible.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Retention, performance, types, lint and the final validation run

- [ ] T131 [P] Add the 90-day retention job (NEW `app/jobs/scheduled/clean_up_embed_host_events.rb`) for `embed_host_events` rows, with a spec (NEW `spec/jobs/scheduled/clean_up_embed_host_events_spec.rb`). Research decision 9.
- [ ] T132 [P] Verify the query plans for the commenter export, the 30-day report and the feed scheduler with `EXPLAIN`, and record the partial-index decision for `embeddable_hosts.feed_url` in the migration review (data-model.md indexes)
- [ ] T133 Measure SC-004 (MODIFY the request specs or a benchmark note in quickstart.md): visitor comment page p95 under 300 ms for a front-page article, and the reader first page p95 under the same budget. Record the numbers in the PR description.
- [ ] T134 [P] Update the TypeScript `Fields` interfaces and type tests for the host and reader payloads when the server output changes (CLAUDE.md, `.skills/discourse-writing-typescript`, "Model types follow the server")
- [ ] T135 Run `bin/lint --fix` on the changed files (or `bin/lint --fix --recent`) after implementation
- [ ] T136 Run the automated checks in `quickstart.md` (the RSpec, QUnit and lint commands listed under "Automated checks") and record the results
- [ ] T137 Walk through quickstart.md manual scenarios A to J on a development site and record any deviation from the expected outcome

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phases 3–10)**: Depend on Foundational. US1 is the MVP. US2 extends the linking core used by US1. US3 extends the list service and visitor view used by US1. US4 provides the team and key setup that the US1 manual flow needs, so US1 can be tested with the model or runner until US4 lands.
- **Polish (Phase 11)**: Depends on the stories it covers

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Needs the linking core and the verifier.
- **US2 (P1)**: Starts after Foundational. Extends the linking core that US1 uses, so it is best finished before US1 is closed.
- **US3 (P1)**: Starts after Foundational. Extends `EmbedReaderComment::List` and the visitor view. Coordinate with US1 on that file.
- **US4 (P2)**: Starts after Foundational. Its guardian and key service are needed by US6 and US7.
- **US5 (P2)**: Starts after Foundational. Independent of the comment flow. Uses the team setting from US4 only for host management.
- **US6 (P2)**: Needs US4 (team and category moderation sync).
- **US7 (P3)**: Needs US4 (host team controller) and the topic-to-host link from Foundational.
- **US8 (P3)**: Needs the feature settings from Foundational. The notice and precondition do not block other stories.

### Within Each User Story

- Tests before implementation where a test is listed
- Models and services before controllers
- Controllers before frontend components that call them
- The story is complete before its checkpoint is reported

### Parallel Opportunities

- Setup tasks marked [P] run together
- Foundational model specs and model files marked [P] run together, but `embeddable_hosts` and `topic_embeds` migrations must be ordered
- Once Foundational is done, US1, US4 and US5 can run in parallel. US2 and US3 must coordinate with US1 on `EmbedReaderController` and `EmbedReaderComment::List`.
- Frontend components marked [P] within a story run in parallel with the backend work for that story

---

## Parallel Example: User Story 1

```bash
# Backend: serializer and update/destroy services are different files
Task: "Create the comment serializer in app/serializers/embed_reader_comment_serializer.rb"
Task: "Create EmbedReaderComment::Update and Destroy in app/services/embed_reader_comment/"

# Frontend: components and tests are different files
Task: "Create comment-list.gjs in frontend/discourse/app/components/embed-reader/"
Task: "Create comment-box.gjs in frontend/discourse/app/components/embed-reader/"
Task: "Create sign-in-control.gjs in frontend/discourse/app/components/embed-reader/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: US1 independent test, plus the US1 part of quickstart scenarios B and C
5. Demo if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1 → test → demo (MVP)
3. US2 and US3 (identity and members-only, both P1). US3 is a release blocker: no beta without it (SC-005)
4. US4 → US5 → US6 (team, feed, moderation, all P2)
5. US7 and US8 (P3), then Polish

### Release Gates

- SC-005 (US3 and US6 read audit) must pass before any host runs with team moderation enabled
- The feature stays behind `embed_conversations_enabled`, off by default, until US8 is complete

---

## Decisions taken without clarification

These decisions were made because no one was available to answer. Each one follows the plan, research or spec, and each can be redirected.

1. **Tests included.** The plan enumerates spec files and quickstart runs them, so test tasks are listed. This is a reading of the plan, not a request in the spec.
2. **Foundational scope.** Token verification, the linking core, the reader controller base, the anonymous-cache bypass, the routes and the schema are blocking. Reader identity is needed by every reader story, so it is not left in US1.
3. **Feed parser location.** `lib/embed_feed/parser.rb` is used. The plan does not name a parser location.
4. **Team name.** Only admins name or change `embeddable_hosts.team_group_id`, as data-model.md decides. Team members change settings, not the team.
5. **Moved-topic handling.** Whether to clear the anonymous cache on category change or accept the one-minute visitor cache is left to the implementer, with the choice recorded in research.md (US3 task).
6. **Story order by priority.** US2 and US3 are P1 in the spec and are placed before US4 (P2). Their implementation depends on the Foundational linking core, not on the host team UI.
7. **Frontend host model.** The host page uses plain service calls unless a WarpDrive model is added, in which case `.skills/discourse-warpdrive-models` applies.
8. **Docs location.** The operator runbook location is left to the team (US8 task).

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- [Story] labels map each task to a user story for traceability
- Each user story phase has a checkpoint and can be validated on its own
- Keys, tokens and emails must never be logged or stored in events (contracts/reader-token.md, FR-033, FR-040)
