# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan makes RSpec and QUnit files deliverables (plan.md "Project Structure", "Testing"), and research.md requires regression specs for the anonymous cache (Decision 6), the guardian scope (Decision 8) and the reader-token rejection cases (contracts/reader-token.md). Each test task sits before the implementation it checks within its story.

**Organization**: Tasks are grouped by user story (priority order from spec.md) so each story can be implemented and tested as an increment. Setup and Foundational work come first.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: US1–US7, mapping to spec.md user stories
- Field constraints cite `data-model.md` as `Entity.field`; settings cite `data-model.md` `Settings`

## Path Notes

- Paths follow plan.md. Where the plan's tree and research.md/quickstart.md disagree, the task uses the research/quickstart name and records the choice in "Decisions Taken Without Clarification" at the end of this file.
- `.specify/memory/constitution.md` is the unfilled template, so no constitution gate applies. The governing rules are `CLAUDE.md` and the skills it names.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and configuration shared by every story

- [ ] T001 Add the `embedded_conversations` settings group to `config/site_settings.yml`: `embedded_conversations_enabled` (boolean, default `false`, client-exposed, FR-038), `embedded_conversations_token_max_age_hours` (integer, default 24, min 1, max 168; data-model.md `Settings`, FR-003, FR-039), `embedded_conversations_feed_interval_minutes` (integer, default 15, min 5; data-model.md `Settings`, FR-029, FR-039), `embedded_conversations_comment_min_trust_level` (trust level, default 0; data-model.md `Settings`, FR-039). Add setting descriptions to `config/locales/server.en.yml`. Follow `.skills/discourse-site-settings`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, token verification and key handling that every story uses. No story work starts before this phase completes.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T002 Verify `PostCreator` option semantics before any comment code is written: read `lib/post_creator.rb` and `lib/guardian/post_guardian.rb`, establish which checks `guardian:` and `skip_guardian:` each skip (trust level, create-permission, rate limit, length, spam, watched words), and record the result under research.md Decision 7 (research Decision 7 verification step; FR-009, FR-010)
- [ ] T003 Verify the anonymous cache mechanism: read `lib/middleware/anonymous_cache.rb` and the cache-control handling in `app/controllers/embed_controller.rb`, confirm the cache key does not include `X-Embed-Reader-Token`, and record the bypass rule (no cacheable marking and `Cache-Control: private, no-store` whenever the header is present) under research.md Decision 6 (FR-014, SC-008)
- [ ] T004 Create the migration that extends `embeddable_hosts` in `db/migrate/<timestamp>_extend_embeddable_hosts_for_embedded_conversations.rb` (follow `.skills/discourse-migration`): add `group_id` (FK `groups`, nullable), `comments_enabled` (boolean, default `false`, not null), `sign_in_url` (string), `feed_url` (string), `feed_intranet` (boolean, default `false`, not null), `feed_next_check_at`, `feed_checked_at` (datetime), `feed_http_status` (integer), `feed_entries_count` (integer, default `0`, not null), `feed_excerpt` (string limit 2000), `feed_error` (string). Add an index on `group_id` and a partial index on `feed_next_check_at` where `feed_url IS NOT NULL`. Field definitions: data-model.md `EmbeddableHost.group_id`, `EmbeddableHost.comments_enabled`, `EmbeddableHost.sign_in_url`, `EmbeddableHost.feed_url`, `EmbeddableHost.feed_intranet`, `EmbeddableHost.feed_next_check_at`, `EmbeddableHost.feed_checked_at`, `EmbeddableHost.feed_http_status`, `EmbeddableHost.feed_entries_count`, `EmbeddableHost.feed_excerpt`, `EmbeddableHost.feed_error`
- [ ] T005 [P] Create the migration `db/migrate/<timestamp>_create_embeddable_host_keys.rb` (follow `.skills/discourse-migration`): table `embeddable_host_keys` with `embeddable_host_id` (FK, `on_delete: cascade`, not null), `key_id` (string limit 32, not null, unique), `encrypted_secret` (string, not null), `expires_at` (datetime, nullable), `created_at` (not null). Add a partial unique index on `embeddable_host_id` where `expires_at IS NULL` (one current key per host) and an index on `(embeddable_host_id, expires_at)`. Definitions: data-model.md `EmbeddableHostKey.key_id`, `EmbeddableHostKey.encrypted_secret`, `EmbeddableHostKey.expires_at`
- [ ] T006 [P] Create the migration `db/migrate/<timestamp>_create_embeddable_host_readers.rb` (follow `.skills/discourse-migration`): table `embeddable_host_readers` with `embeddable_host_id` (FK, `on_delete: cascade`, not null), `external_reader_id` (string limit 255, not null), `user_id` (FK `users`, not null), `last_seen_at` (datetime, not null), `avatar_url` (string limit 2048, nullable; deviation, see Decisions), `created_at` (not null). Add a unique index on `(embeddable_host_id, external_reader_id)` and an index on `user_id`. No email, IP or other contact column (FR-036). Definitions: data-model.md `EmbeddableHostReader.external_reader_id`, `EmbeddableHostReader.user_id`, `EmbeddableHostReader.last_seen_at`; contracts/reader-token.md `avatar_url` ≤ 2048 chars
- [ ] T007 Extend `app/models/embeddable_host.rb`: `belongs_to :group` (optional), `has_many :keys` (EmbeddableHostKey), `has_many :readers` (EmbeddableHostReader); validate `feed_url` as an http/https URL and, unless `feed_intranet` is set, pass `FinalDestination.new(url).validate_uri` (data-model.md `EmbeddableHost.feed_url`, `EmbeddableHost.feed_intranet`); clear `EmbeddableHost.host_cache` when `comments_enabled` or `group_id` changes (data-model.md State)
- [ ] T008 [P] Create `app/models/embeddable_host_key.rb`: `belongs_to :embeddable_host`; scope `accepted` for `expires_at IS NULL OR expires_at > now` (data-model.md `EmbeddableHostKey.expires_at`); generate `key_id` as a random 32-character public identifier that is unique (data-model.md `EmbeddableHostKey.key_id`); exclude `encrypted_secret` from any serialisation
- [ ] T009 [P] Create `app/models/embeddable_host_reader.rb`: `belongs_to :embeddable_host` and `belongs_to :user`; validate `external_reader_id` presence and length ≤ 255 (data-model.md `EmbeddableHostReader.external_reader_id`); validate `avatar_url` as http(s) ≤ 2048 chars; no email or IP attribute (FR-036)
- [ ] T010 [P] Create `lib/embedded_conversations/key_encryption.rb`: a `MessageEncryptor` keyed from `Rails.application.key_generator` with a fixed purpose string; `encrypt(secret)` and `decrypt(ciphertext)` used only for `EmbeddableHostKey.encrypted_secret` (data-model.md `EmbeddableHostKey.encrypted_secret`; research Decision 3; quickstart troubleshooting for `secret_key_base` change)
- [ ] T011 Create `lib/embedded_conversations/reader_token.rb`: parse and verify the compact HS256 token exactly as contracts/reader-token.md "Verification" steps 1–6: three base64url segments; header `alg` must equal `HS256`; `kid` resolves to an accepted `EmbeddableHostKey` (data-model.md `EmbeddableHostKey.expires_at`); HMAC via `OpenSSL::HMAC` compared with `ActiveSupport::SecurityUtils.secure_compare`; payload `host` equals the host record; `iat` not more than 5 minutes ahead; `exp` in the future and `exp - iat` ≤ `embedded_conversations_token_max_age_hours` × 3600 (data-model.md `Settings`); `sub` 1–255 chars; `name` ≤ 255; `avatar_url` http(s) ≤ 2048; `email` valid. Return the verified payload or `nil` (visitor). Never reveal the reason to the caller (contracts/reader-token.md step 7)
- [ ] T012 Create `lib/guardian/embeddable_host_guardian.rb` and register it in `lib/guardian.rb` alongside the existing guardian modules: `can_manage_embeddable_host?(host)` is true for admins and for members of `host.group_id`; false otherwise so callers return 404 (contracts/host-endpoints.md; FR-018)
- [ ] T013 Write `spec/lib/embedded_conversations/reader_token_spec.rb` covering every case in contracts/reader-token.md "Tests must cover": unsigned, wrong `kid`, expired key, rotated-out key after 1 hour, host mismatch, `alg` other than HS256, `exp` beyond the cap, `iat` in the future, and a valid token; include the feature-off case (FR-001, FR-002, FR-003)
- [ ] T014 [P] Write `spec/lib/embedded_conversations/key_encryption_spec.rb`: round trip; ciphertext differs from plaintext; decryption with a different `secret_key_base` fails (research Decision 3)
- [ ] T015 [P] Write `spec/models/embeddable_host_key_spec.rb`: `accepted` scope includes the current key and an unexpired key, excludes an expired key; the partial unique index allows only one current key per host (data-model.md `EmbeddableHostKey`)

**Checkpoint**: Schema, models, token verification and key encryption are in place and tested. Story work can begin.

---

## Phase 3: User Story 1 - Signed-in host reader comments under an article (Priority: P1) 🎯 MVP

**Goal**: A reader signed in on the host site sees a comment box naming their forum username, posts, edits and deletes comments inside the embed, and is linked to one forum account by email. A visitor sees comments and a "Sign in to comment" action. The host team (here, admins or the team group) can generate a key and turn commenting on.

**Independent Test**: On a host with commenting on, sign in on the host site, open an article, post a comment in the embedded box, and confirm it appears immediately under the reader's forum account, with no new tab, no sign-up and no cookie prompt.

### Tests for User Story 1

- [ ] T016 [P] [US1] Write `spec/services/embedded_conversations/resolve_reader_spec.rb`: token resolves to an existing account with the same email (FR-004); a new account gets a verified email and a suggested username (FR-004); the same email on two hosts resolves to one account (spec Key Entities); a changed host email does not re-link or merge (spec Edge Cases); a suspended account yields a visitor with an explanation and creates no account (spec Edge Cases); avatar is set at creation and when `avatar_url` changes (FR-005); `last_seen_at` is written at most once per hour (data-model.md `EmbeddableHostReader.last_seen_at`)
- [ ] T017 [P] [US1] Write `spec/services/embedded_comments/create_spec.rb`: feature off refused; commenting off refused with no post created (FR-024, spec Edge Cases); topic outside the host's category refused; topic the account cannot see refused; reader below `embedded_conversations_comment_min_trust_level` gets a 403 that says so (FR-039); reader outside the topic's create groups can still post (FR-009); length, rate-limit, spam and watched-word failures still apply (FR-010); closed or hidden topic returns `topic_unavailable` (spec Edge Cases)
- [ ] T018 [P] [US1] Write `spec/requests/embedding_hosts_controller_spec.rb` (first part): `GET /embedding/hosts/:id` returns 404 for non-members and 200 for team members and admins; response contains `key_id` and never the secret (FR-020); `POST /embedding/hosts/:id/sign-in-key` returns 201 with the secret once; `PUT /embedding/hosts/:id/settings` accepts `comments_enabled` and `sign_in_url` from a team member; turning commenting on for a host with no team by a non-admin is refused (data-model.md `EmbeddableHost.comments_enabled` rule)
- [ ] T019 [US1] Extend `spec/requests/embed_controller_spec.rb` for the comment view: signed-in reader sees "Commenting as <username>" (FR-008); visitor sees the comments and "Sign in to comment" linking to the host sign-in address (FR-006); commenting off shows no box and readable comments (US1 AS6); feature off behaves as today (FR-038); a request carrying `X-Embed-Reader-Token` is never served from the anonymous cache and a following visitor request gets the public view (research Decision 6, quickstart V12)
- [ ] T020 [US1] Extend `spec/requests/embed_controller_spec.rb` for write actions: `POST /embed/comments` returns 201 with `Location` and the post; missing or invalid token returns 401 with `sign_in_required` and `sign_in_url`; `PUT /embed/comments/:post_id` returns 200 for own post and 403 otherwise (FR-012); `DELETE /embed/comments/:post_id` returns 204 for own post and 403 otherwise (FR-012); 409, 422 and 429 shapes per contracts/embed-endpoints.md
- [ ] T021 [P] [US1] Write `frontend/discourse/tests/unit/lib/embedded-conversations/embed-script-test.js`: messages accepted only from the registered host origin; other origins ignored; the token is held in memory and not written to storage or a URL (contracts/reader-token.md Transport)
- [ ] T022 [P] [US1] Write `frontend/discourse/tests/integration/components/embedding-host-test.gjs` (minimal page): generate a key and show the secret once with a copy action; turn commenting on and off; set the sign-in address; errors shown in sentence case

### Implementation for User Story 1

- [ ] T023 [US1] Create `app/services/embedded_conversations/resolve_reader.rb` (`Service::Base`, per `.skills/discourse-service-authoring`): map verified token payload to `EmbeddableHostReader` by `(embeddable_host_id, external_reader_id)` (data-model.md `EmbeddableHostReader.external_reader_id`); on first use find the account by email through the lookup in `lib/discourse_connect_base.rb`, otherwise create it with the token's name, a verified email and a suggested username; create the link (`EmbeddableHostReader.user_id`); import the avatar through the existing avatar path, which must use `FinalDestination` (data-model.md "Existing (used)"); update `last_seen_at` at most hourly; never merge or re-link (spec Assumptions)
- [ ] T024 [US1] Create `app/services/embedded_comments/create.rb` (class `EmbeddedComments::Create`, Service::Base, research Decision 7): verify feature on, token resolved, host commenting on, topic belongs to the host category, linked account can see the topic, trust level met; call `PostCreator` with the linked user and the guardian option that skips only the category create-permission check (per T002); map failures to the reason keys used by contracts/embed-endpoints.md (401, 403, 409, 422, 429)
- [ ] T025 [P] [US1] Create `app/services/embedded_comments/edit.rb`: edit allowed when `guardian.can_edit_post` allows the same post for the linked account (FR-012); returns the updated post
- [ ] T026 [P] [US1] Create `app/services/embedded_comments/delete.rb`: delete allowed when the forum allows the same account to delete the post (FR-012)
- [ ] T027 [US1] Create `app/services/embedded_conversations/generate_sign_in_key.rb` (generate branch only; rotation is added in T058): create a current `EmbeddableHostKey` with a random `key_id` (data-model.md `EmbeddableHostKey.key_id`) and an encrypted secret via `lib/embedded_conversations/key_encryption.rb`; return `key_id` and the plaintext secret once (FR-020)
- [ ] T028 [US1] Create `app/services/embedded_conversations/update_host_settings.rb`: accept `comments_enabled` and `sign_in_url` (http(s)) for this story (data-model.md `EmbeddableHost.comments_enabled`, `EmbeddableHost.sign_in_url`); refuse `comments_enabled = true` when `group_id` is null unless the actor is an admin (data-model.md `EmbeddableHost.group_id` rule, FR-024); return the updated host
- [ ] T029 [US1] Create `app/controllers/embedding_hosts_controller.rb`: `show` (GET `/embedding/hosts/:id`), `generate_sign_in_key` (POST `/embedding/hosts/:id/sign-in-key`, 201), `update_settings` (PUT `/embedding/hosts/:id/settings`, 200 with host, 422 on validation); authorise with `can_manage_embeddable_host?` and return 404 for others; return 404 when the feature setting is off; keep thin, calling services (CLAUDE.md "Services")
- [ ] T030 [US1] Add routes in `config/routes.rb`: `GET /embedding/hosts/:id`, `POST /embedding/hosts/:id/sign-in-key`, `PUT /embedding/hosts/:id/settings`, `POST /embed/comments`, `PUT /embed/comments/:post_id`, `DELETE /embed/comments/:post_id`
- [ ] T031 [US1] Create the embed post serializer for the 201 response in `app/serializers/embed_post_serializer.rb` (or reuse an existing one if it fits): include only what the embed displays (username, name, avatar, cooked body, post id, created time); no email or IP (FR-036)
- [ ] T032 [US1] Extend `app/controllers/embed_controller.rb#comments`: read `X-Embed-Reader-Token`, verify via `lib/embedded_conversations/reader_token.rb`, resolve via `EmbeddedConversations::ResolveReader`; fall back to visitor on any failure; set `Cache-Control: private, no-store` and skip the anonymous cache when the header is present (T003 rule); pass the host sign-in address and commenting state to the view
- [ ] T033 [US1] Update `app/views/embed/comments.html.erb`: comment box reading "Commenting as %{username}" (escaped output, no `{{{ }}}`-style raw output); "Sign in to comment" action linking to the host sign-in address (escaped); no box when commenting is off; all strings translatable in `config/locales/client.en.yml` or `server.en.yml`
- [ ] T034 [US1] Extend `app/controllers/embed_controller.rb` with `create`, `update` and `destroy` for `/embed/comments`: call `EmbeddedComments::Create`, `Edit` and `Delete`; respond 201 with `Location` and the serialised post, 200 with the updated post, 204 on delete; 401 `sign_in_required`, 403 with reason key and message, 409 `topic_unavailable`, 422 standard errors, 429 standard response
- [ ] T035 [US1] Update `public/javascripts/embed.js`: post `dce:ready` to the parent; accept `dce:reader` only from the registered host origin; hold the token in memory only and send it as `X-Embed-Reader-Token`; append the created comment from the 201 response immediately (FR-011); on 401 show the visitor view with "Sign in to comment"; on 409 refresh the list; on 403 show the message and remove the box when commenting is off (spec Edge Cases); no cookies
- [ ] T036 [US1] Create the minimal host page route in `frontend/discourse/app/routes/embedding-host.js`, controller in `frontend/discourse/app/controllers/embedding-host.js`, template `frontend/discourse/app/templates/embedding-host.gjs` (built from `d-*` ui-kit primitives and FormKit per `docs/developer-guides/docs/03-code-internals/02-ui-kit.md` and `22-form-kit.md`), and register `/embedding/:id` in `frontend/discourse/app/router.js`
- [ ] T037 [US1] Create `frontend/discourse/app/components/embedding-host/sign-in-key.gjs`: generate action; secret shown once in full with a copy button; no secret shown after the page is left (FR-020); no empty backing class (CLAUDE.md)
- [ ] T038 [US1] Create `frontend/discourse/app/components/embedding-host/comment-settings.gjs`: commenting on/off and sign-in address via FormKit, calling `PUT /embedding/hosts/:id/settings`

**Checkpoint**: A signed-in host reader can comment, edit and delete inside the embed; a visitor sees comments and a sign-in action; a team member or admin can generate a key and turn commenting on. This is the MVP.

---

## Phase 4: User Story 2 - Reader continues the discussion on the forum already signed in (Priority: P1)

**Goal**: "Open full discussion" opens the topic in a new tab, signed in as the same linked account, through a single-use 60-second handoff code.

**Independent Test**: As a host reader who has commented in the embed, select "Open full discussion" and confirm the forum opens on the topic signed in as the same username, and that reusing the handoff link does not sign in.

### Tests for User Story 2

- [ ] T039 [P] [US2] Write `spec/requests/embed_handoff_controller_spec.rb`: `POST /embed/handoff` returns 200 with a `url` for a valid token and 401 otherwise (contracts/embed-endpoints.md); the code is bound to the linked user; `GET /embed/handoff/:code` logs in once and redirects 302 to the topic; a second use redirects as a visitor and does not log in; an expired code (over 60 seconds, time-travel) does not log in; responses carry `Cache-Control: no-store`; POST without the token header is refused (research Decision 5)

### Implementation for User Story 2

- [ ] T040 [US2] Create `app/services/embedded_conversations/start_handoff.rb`: generate a random code, store it in Redis with a 60-second TTL bound to the linked user id, and provide an atomic get-and-delete consume method (research Decision 5; FR-007)
- [ ] T041 [US2] Create `app/controllers/embed_handoff_controller.rb`: `create` (POST `/embed/handoff`, 200 with `url` = `/embed/handoff/<code>` on the forum, 401 otherwise) and `show` (GET `/embed/handoff/:code`: consume the code, log in through the existing session creation path, redirect 302 to `/t/<slug>/<id>`; invalid, used or expired codes redirect to the topic as a visitor without logging in); `Cache-Control: no-store`
- [ ] T042 [US2] Add routes `POST /embed/handoff` and `GET /embed/handoff/:code` in `config/routes.rb`
- [ ] T043 [US2] Update `public/javascripts/embed.js`: "Open full discussion" opens a new tab first and then sets its location to the returned handoff URL to avoid popup blocking (research Decision 5); on 401 show the visitor view and the host sign-in prompt (US2 AS2)

**Checkpoint**: Reader can open the full discussion already signed in; reused or expired codes do not sign in.

---

## Phase 5: User Story 3 - Members-only articles keep members-only comments (Priority: P1)

**Goal**: For a topic in a category the reader cannot read, the embed shows only the comment count and "Members can join this conversation". Visibility is evaluated on every load.

**Independent Test**: Put an article's topic in a category readable only by group G; load it as a G member, a signed-in outsider and a visitor; only the G member sees comments and the box.

### Tests for User Story 3

- [ ] T044 [US3] Extend `spec/requests/embed_controller_spec.rb` for restricted articles: group G member sees comments and box (US3 AS1); signed-in outsider sees count and teaser with no comment text, names, avatars or box (US3 AS2, FR-014); visitor sees the same teaser (FR-016); after joining G the next load shows comments, and after removal the next load shows the teaser (FR-015, US3 AS4–5); `GET /embed/count` still respects `can_see?`; cache isolation on a restricted and an open article: visitor after reader gets only public content (quickstart V11, V12, SC-008)

### Implementation for User Story 3

- [ ] T045 [US3] Update `app/controllers/embed_controller.rb#comments`: evaluate `guardian.can_see?(topic)` for the reader's linked account, or for the visitor guardian, on every request; when not visible render the restricted branch with only the comment count (FR-014, FR-015, FR-016)
- [ ] T046 [US3] Update `app/views/embed/comments.html.erb`: restricted branch shows the comment count and "Members can join this conversation"; no commenter names, avatars, comment text or box (FR-014)
- [ ] T047 [US3] Adjust cache headers in `app/controllers/embed_controller.rb`: reader-specific responses, including member views of restricted topics, are `private, no-store`; the visitor teaser for restricted topics may keep the existing 1-minute public cache (contracts/embed-endpoints.md; research Decision 6)

**Checkpoint**: Members-only articles show comments only to members, on every load, without leaking through the cache.

---

## Phase 6: User Story 4 - Desk sets up and runs its own host (Priority: P2)

**Goal**: A host team member (not staff) opens the host from "Embedding" in the user menu, generates or rotates the key with a 1-hour grace period, sets the category within the team's permissions, and sees each change recorded in the staff action log. Admins create hosts and name the team.

**Independent Test**: As a team member (not staff), open the host from the user menu, generate a key, turn commenting on, change the category to one the team may post in, and confirm each change is saved; as a user outside the team, confirm the host page is refused.

### Tests for User Story 4

- [ ] T048 [P] [US4] Write `spec/services/embedded_conversations/generate_sign_in_key_spec.rb`: first call creates the current key; rotation makes the new key current immediately; the previous key is accepted until `now + 1 hour` and rejected after (FR-021; data-model.md `EmbeddableHostKey.expires_at`); the secret appears only in the return value (FR-020); the staff log entry has no secret
- [ ] T049 [P] [US4] Write `spec/services/embedded_conversations/update_host_settings_spec.rb`: team member may choose only categories the team's members can create topics in, otherwise refused with a clear message (FR-022, US4 AS5; data-model.md `EmbeddableHost.category_id`); admin may choose any category; team member setting `feed_intranet` is refused (contracts/host-endpoints.md); changes logged with changed fields and no secrets (FR-040); a removed team member's next action is refused (spec Edge Cases)
- [ ] T050 [US4] Extend `spec/requests/embedding_hosts_controller_spec.rb`: rotation response includes `previous_key_expires_at` one hour ahead (contracts/host-endpoints.md); key generation is rate limited (429); team member access persists only while in the group; a host with no team keeps working and commenting stays off (FR-024)
- [ ] T051 [P] [US4] Extend `spec/requests/admin/embeddable_hosts_controller_spec.rb`: `group_id` accepted on create and update; team change and create/delete are recorded in the staff action log via `log_embeddable_host` (US4 AS7, FR-017)
- [ ] T052 [P] [US4] Extend `spec/models/embeddable_host_spec.rb`: `group_id` optional; a host has at most one team; one group may be the team of several hosts (FR-017); a host without a team is valid (FR-024)
- [ ] T053 [P] [US4] Write `spec/jobs/scheduled/clean_up_embeddable_host_keys_spec.rb`: expired keys (`expires_at <= now`) are removed; the current key and unexpired keys are kept (data-model.md `EmbeddableHostKey` rules)

### Implementation for User Story 4

- [ ] T054 [US4] Extend `app/services/embedded_conversations/generate_sign_in_key.rb` with the rotation branch: in a transaction insert the new current key and set the previous current key's `expires_at` to `now + 1 hour` (data-model.md `EmbeddableHostKey.expires_at`, FR-021); return `key_id`, secret and `previous_key_expires_at`
- [ ] T055 [US4] Create `app/jobs/scheduled/clean_up_embeddable_host_keys.rb`: daily job that deletes keys with `expires_at <= now` in batches (`in_batches`, CLAUDE.md "Database & Performance"); keeps only what the verifier needs (data-model.md `EmbeddableHostKey.expires_at`)
- [ ] T056 [US4] Extend `app/services/embedded_conversations/update_host_settings.rb`: add `group_id` (admin only; FR-017), `category_id` (team members limited to categories where the team's members can create topics, else 422 with a clear message; admins unrestricted; applies to new articles only, US4 AS4) (data-model.md `EmbeddableHost.category_id`, `EmbeddableHost.group_id`); refuse `feed_intranet` changes from non-admins (contracts/host-endpoints.md)
- [ ] T057 [US4] Update `app/controllers/admin/embeddable_hosts_controller.rb`: accept `group_id` on create and update; call `log_embeddable_host` for create, update, delete including team changes (FR-017, FR-040)
- [ ] T058 [US4] Extend `app/services/staff_action_logger.rb` `log_embeddable_host`: record changed fields with old and new values, excluding secrets; add actions `embeddable_host_key_generated` and `embeddable_host_key_rotated` without the secret (FR-040; contracts/host-endpoints.md)
- [ ] T059 [US4] Extend `app/controllers/embedding_hosts_controller.rb`: sign-in-key rotation (201, same endpoint as generate), rate limit on key generation (429), and `index` (GET `/embedding/hosts`) returning hosts whose team the current user belongs to, for the user menu
- [ ] T060 [US4] Create `frontend/discourse/app/components/user-menu/embedding-hosts.gjs` (or the existing user-menu item pattern in `frontend/discourse/app/components/user-menu/`): "Embedding" entry listing the user's hosts; hidden for users with no team host (FR-018, US4 AS1)
- [ ] T061 [US4] Extend the host page (`frontend/discourse/app/templates/embedding-host.gjs`, `frontend/discourse/app/controllers/embedding-host.js`): show team, category chooser limited to permitted categories (FormKit), rotate-key action with the new secret shown once, and a handled "removed from team" error state (US4 AS6; spec Edge Cases)
- [ ] T062 [US4] Create `frontend/discourse/app/components/embedding-host/category-select.gjs` and `frontend/discourse/app/components/embedding-host/rotate-key.gjs` using ui-kit and FormKit; sentence case; translatable strings
- [ ] T063 [US4] Update `frontend/discourse/admin/components/admin-embedding-host-form.gjs`: add a team (group) chooser via FormKit that saves `group_id` (FR-017, US4 AS7)
- [ ] T064 [US4] Extend `frontend/discourse/tests/integration/components/embedding-host-test.gjs`: rotate shows the new secret once; category options limited to permitted categories; the user-menu entry is absent for non-members

**Checkpoint**: Desk teams self-serve keys, commenting, category and the 1-hour rotation grace; every change is logged; outsiders are refused.

---

## Phase 7: User Story 5 - Desk moderates the comments under its articles (Priority: P2)

**Goal**: Team members use the existing category moderator tools on topics and posts in their host's category. Moderation follows team and category changes through the guardian scope, not synced `CategoryModerationGroup` rows.

**Independent Test**: Flag a comment on an article in the host's category; as a team member confirm the flag appears in the review queue and hiding the comment and closing the topic succeed; as an outsider confirm the actions are unavailable.

### Tests for User Story 5

- [ ] T065 [P] [US5] Extend `spec/lib/guardian_spec.rb`: `category_group_moderator_scope` includes host categories for team members when the setting is on and matches the pre-feature scope when off (research Decision 8 risk); query count does not grow with the number of hosts (N+1 check, research Decision 8); team change G1→G2 removes G1 unless another host with the same category and a different team still gives it (FR-026, US5 AS3); category change moves moderation (US5 AS4); host deletion removes it (US5 AS5)
- [ ] T066 [P] [US5] Write `spec/lib/guardian/embeddable_host_moderation_spec.rb`: a team member can hide, delete, close, pin and unlist topics and posts in the host category (FR-025); flags on comments appear in the review queue for the team (US5 AS1); each action is recorded in the staff action log and review history (FR-027); an outsider cannot do these actions (US5 AS2)

### Implementation for User Story 5

- [ ] T067 [US5] Extend `lib/guardian.rb` `category_group_moderator_scope`: when `embedded_conversations_enabled`, include categories of hosts whose `group_id` is one of the user's group ids, in one memoised query (data-model.md `EmbeddableHost.group_id`, `EmbeddableHost.category_id`; research Decision 8); do not write `CategoryModerationGroup` rows
- [ ] T068 [US5] Verify and adjust review-queue visibility for host categories in `lib/topics_filter.rb` and the reviewable guardian code, so team members see flags on comments in their host category (US5 AS1)
- [ ] T069 [US5] Verify that hide, delete, close, pin and unlist in `lib/guardian/post_guardian.rb` and `lib/guardian/topic_guardian.rb` accept the extended scope with no change to the actions themselves (spec Assumptions: no new moderation actions)
- [ ] T070 [US5] Audit reader-facing moderation notices and the embed view so they say "the moderators" and never name the host team (FR-028); update strings in `config/locales/server.en.yml`

**Checkpoint**: Team moderation works through existing tools, follows team and category changes, and leaves admin-made moderation rows untouched.

---

## Phase 8: User Story 6 - New articles get comments as soon as they are published (Priority: P2)

**Goal**: A host's article feed (RSS 2.0, Atom 1.0 or sitemap) is checked about every 15 minutes; new entries become topics via `TopicEmbed.import`; the host page shows the last check. Intranet feeds are gated on security review.

**Independent Test**: Set a feed URL, publish an article with a link on that host, confirm a topic within 15 minutes; then break the feed URL and confirm the host page shows the failure with an excerpt.

### Tests for User Story 6

- [ ] T071 [US6] Extend `spec/models/embeddable_host_spec.rb`: `feed_url` must be http or https; `feed_url` must pass `FinalDestination.new(url).validate_uri` unless `feed_intranet` is set (data-model.md `EmbeddableHost.feed_url`, `EmbeddableHost.feed_intranet`); `feed_next_check_at` is set when a feed URL is saved
- [ ] T072 [P] [US6] Write `spec/jobs/scheduled/poll_embeddable_host_feeds_spec.rb`: RSS 2.0, Atom 1.0 and sitemap with last-modified dates imported (FR-031); feed over 5 MB rejected with a size error in `feed_error` (FR-031, spec Edge Cases); at most 100 new entries per check (FR-031, US6 AS6); changed entry updates the first post and keeps topic and comments (FR-030, US6 AS3); entry whose link is outside the host skipped (US6 AS2); same link on a second host gives no duplicate (spec Edge Cases); entry with no usable content skipped with a note (spec Edge Cases); error response stores status, zero entries and excerpt of at most 2,000 characters (FR-032, US6 AS4); scheduler picks only due feeds (data-model.md `EmbeddableHost.feed_next_check_at`); interval cannot go below 5 minutes (FR-029)
- [ ] T073 [P] [US6] Write `spec/lib/embedded_conversations/feed_parser_spec.rb`: parses RSS 2.0, Atom 1.0 and sitemap XML into entries with url, title, body and last-modified; malformed XML returns a parse error
- [ ] T074 [US6] Extend `spec/requests/embedding_hosts_controller_spec.rb`: `POST /embedding/hosts/:id/feed-check` returns 202; a second request within 5 minutes returns 429 (contracts/host-endpoints.md); `GET` includes the feed object (`checked_at`, `http_status`, `entries_count`, `excerpt`, `error`) and no secret

### Implementation for User Story 6

- [ ] T075 [US6] Extend `app/services/embedded_conversations/update_host_settings.rb`: `feed_url` (http(s) or null, `FinalDestination` validation unless intranet) and the rule that only admins may set `feed_intranet` (data-model.md `EmbeddableHost.feed_url`, `EmbeddableHost.feed_intranet`; contracts/host-endpoints.md)
- [ ] T076 [P] [US6] Create `lib/embedded_conversations/feed_parser.rb`: Nokogiri parser for RSS 2.0, Atom 1.0 and sitemap XML with last-modified; returns entries of url, title, body and last-modified; no I/O (plan.md Technical Context; research Decision 9). Not in plan.md's tree; see Decisions
- [ ] T077 [US6] Create `app/services/embedded_conversations/poll_feed.rb`: fetch with `FinalDestination::HTTP`, validating every redirect hop with `FinalDestination.new(url).validate_uri` or via `FinalDestination#get` (CLAUDE.md SSRF rule); cap the body at 5 MB (`feed_error`); parse via `FeedParser`; import at most 100 new entries whose link host matches the host via `TopicEmbed.import` (research Decision 9); store `feed_checked_at`, `feed_http_status`, `feed_entries_count` (default 0, data-model.md `EmbeddableHost.feed_entries_count`), `feed_excerpt` (string 2000, data-model.md `EmbeddableHost.feed_excerpt`), `feed_error`; set `feed_next_check_at` to now plus the interval, minimum 5 minutes (data-model.md `Settings`, `EmbeddableHost.feed_next_check_at`)
- [ ] T078 [US6] Create `app/jobs/scheduled/poll_embeddable_host_feeds.rb`: 5-minute tick selecting hosts with `feed_url IS NOT NULL` and `feed_next_check_at <= now` (uses the partial index in data-model.md `EmbeddableHost.feed_next_check_at`); calls `PollFeed` per host
- [ ] T079 [US6] Add `POST /embedding/hosts/:id/feed-check` to `app/controllers/embedding_hosts_controller.rb` and `config/routes.rb`: 202 with the job queued; one request per host per 5 minutes (429) (contracts/host-endpoints.md)
- [ ] T080 [US6] Create `frontend/discourse/app/components/embedding-host/feed-status.gjs`: feed URL field (FormKit), last check time, HTTP status, entries count, excerpt (at most 2,000 characters) and "check now" action; intranet toggle shown to admins only and only after T083 is approved
- [ ] T081 [US6] Extend `frontend/discourse/tests/integration/components/embedding-host-test.gjs`: feed status renders time, status, count and excerpt; team member has no intranet toggle
- [ ] T082 [P] [US6] Intranet exception in `lib/final_destination.rb`: an explicit, narrowly scoped option that permits private-network addresses only when the caller passes it and the host is an admin-configured intranet host; per-hop validation kept for all other hosts (research Decision 9; FR-033). **BLOCKED: requires security review before merge** (plan.md Complexity Tracking). Do not merge until the review approves
- [ ] T083 [US6] Wire the intranet option into `app/services/embedded_conversations/poll_feed.rb` only when `feed_intranet` is set and T082 is approved; if not approved, leave `feed_intranet` admin-visible but unusable and document that in the host page (plan.md Delivery Slice 4). **Blocked by T082**

**Checkpoint**: Feeds import new articles within the check interval; failures show time, status and excerpt; intranet waits on security review.

---

## Phase 9: User Story 7 - Host team reviews activity and exports commenters (Priority: P3)

**Goal**: The host page shows comments per article and active commenters over 30 days; team members download a commenter CSV for a chosen period, without email or IP columns; downloads are logged.

**Independent Test**: With comments in the last 30 days, open the host page, confirm per-article counts and the 30-day active commenter count, download the CSV, and confirm the required columns and no email or IP column.

### Tests for User Story 7

- [ ] T084 [P] [US7] Write `spec/services/embedded_conversations/export_commenters_spec.rb`: one row per reader who commented in the period on the host's articles (contracts/host-endpoints.md); columns equal the admin user export columns minus email and IP, plus `comment_count` and `last_comment_at` (FR-035); no email or IP column in any case (FR-036, SC-009); more than 50,000 rows refused with 422 (contracts/host-endpoints.md); a range over 366 days refused (contracts/host-endpoints.md)
- [ ] T085 [US7] Extend `spec/requests/embedding_hosts_controller_spec.rb`: activity block returns `comments_by_article` and `active_commenters_30d` (FR-034); `GET /embedding/hosts/:id/commenters.csv` returns 200 with `text/csv` and `attachment`; download recorded in the staff action log (FR-040)

### Implementation for User Story 7

- [ ] T086 [US7] Create `app/services/embedded_conversations/host_activity.rb`: comments per article and active commenters over the last 30 days as the queries in data-model.md "Reporting queries" (posts in the host's topics, `post_number > 1`, `deleted_at IS NULL`, `created_at` in window; active commenters restricted to linked readers of the host); check with `explain` (research Decision 12)
- [ ] T087 [US7] If the `explain` check in T086 shows no usable index on `posts (topic_id, created_at)`, add `db/migrate/<timestamp>_index_posts_for_embedded_conversation_activity.rb` following `.skills/discourse-migration` (concurrent index, `disable_ddl_transaction!`)
- [ ] T088 [US7] Create `app/services/embedded_conversations/export_commenters.rb`: stream the CSV; columns from the admin user export list (locate it in the admin user export code) minus email and IP, plus `comment_count` and `last_comment_at`; rows from `embeddable_host_readers` joined to the period's comments (data-model.md `EmbeddableHostReader.user_id`); row cap 50,000; log the download in the staff action log (FR-040; research Decision 10)
- [ ] T089 [US7] Add `GET /embedding/hosts/:id/commenters.csv` (`start_date` and `end_date` required, at most 366 days apart) to `app/controllers/embedding_hosts_controller.rb` and `config/routes.rb`; include `activity` in the `show` response
- [ ] T090 [US7] Create `frontend/discourse/app/components/embedding-host/activity.gjs` (per-article counts, 30-day active commenters) and `frontend/discourse/app/components/embedding-host/commenter-export.gjs` (FormKit date range, download link) using ui-kit primitives
- [ ] T091 [US7] Extend `frontend/discourse/tests/integration/components/embedding-host-test.gjs`: activity counts render; export form enforces the date range and shows the row-cap message

**Checkpoint**: Team members see activity and export commenters without any contact data; downloads are logged.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story checks, validation and hand-off

- [ ] T092 [P] Verify SC-009 and FR-036 across all surfaces: write `spec/requests/embedding_privacy_spec.rb` asserting no email or IP appears in host JSON, commenter CSV, comment JSON or moderation views for team members
- [ ] T093 [P] Verify the feature-off behaviour (FR-038, quickstart V22): `spec/requests/embed_feature_off_spec.rb` asserting every new endpoint returns 404 and the existing embed endpoints behave as before
- [ ] T094 [P] Verify the query path for the comment page is not slower for visitors (SC-004, SC-005): check the query count for `GET /embed/comments` with many comments using the existing query-count helper, and confirm visitor responses keep the public cache
- [ ] T095 If the host page or embed response shape changed a typed model, update its `Fields` interface and type test in the same change (CLAUDE.md "Model types follow the server"; `.skills/discourse-writing-typescript`)
- [ ] T096 Run the server specs in quickstart.md "Run the automated checks" and `bin/qunit` on the new frontend tests; fix failures
- [ ] T097 Run quickstart.md validation scenarios V1–V22 on a local forum and record the outcome for each scenario
- [ ] T098 Run `bin/lint --fix --recent` once after implementation is complete, per CLAUDE.md
- [ ] T099 Record the security-review gate in the PR description: the `FinalDestination` intranet option (T082) and the `PostCreator` permission exception (T024, research Decision 7) must be reviewed before merge (plan.md Complexity Tracking)
- [ ] T100 Persist deviations for all developers: update `data-model.md` for the `avatar_url` column (T006), `research.md` for the service and file names (see Decisions), and `plan.md` Project Structure for `feed_parser.rb` and `host_activity.rb`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational. It is the MVP and the base for US2, US3, US4 and US7
- **US2 (Phase 4)**: Depends on US1 (embed identity, `embed.js`)
- **US3 (Phase 5)**: Depends on US1 (embed controller and view)
- **US4 (Phase 6)**: Depends on Foundational and US1 (host page, settings service)
- **US5 (Phase 7)**: Depends on US4 (team group and category on hosts)
- **US6 (Phase 8)**: Depends on US4 (settings service and host page)
- **US7 (Phase 9)**: Depends on US1 (linked readers) and US4 (host page)
- **Polish (Final Phase)**: Depends on the stories being built

The spec's template says most stories are independent. That does not hold here: the P2 and P3 stories build on the P1 identity link and on the team model. Delivery follows the plan's slices.

### Within Each User Story

- Tests before implementation for the same behaviour
- Services before controllers; controllers before the front end
- Story complete before the next priority

### Parallel Opportunities

- Phase 2: T005, T006 (migrations), T008, T009, T010 (models and encryption), T014, T015 (specs) in parallel after T004 and T007 as needed
- US1 tests: T016, T017, T018, T021, T022 in parallel; T019 and T020 share a file and run in sequence
- US1 services: T025 and T026 in parallel
- US4 tests: T048, T051, T052, T053 in parallel
- US6: T072, T073 in parallel; T076 (parser) in parallel with the service task
- US7: T084 in parallel with the activity service T086
- Polish: T092, T093, T094 in parallel

---

## Parallel Example: User Story 1

```bash
# Tests in parallel (different files):
Task: "T016 resolve_reader_spec.rb in spec/services/embedded_conversations/"
Task: "T017 create_spec.rb in spec/services/embedded_comments/"
Task: "T018 embedding_hosts_controller_spec.rb in spec/requests/"
Task: "T021 embed-script-test.js in frontend/discourse/tests/unit/lib/embedded-conversations/"
Task: "T022 embedding-host-test.gjs in frontend/discourse/tests/integration/components/"

# Services in parallel (different files):
Task: "T025 edit.rb in app/services/embedded_comments/"
Task: "T026 delete.rb in app/services/embedded_comments/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001)
2. Complete Phase 2: Foundational (T002–T015)
3. Complete Phase 3: US1 (T016–T038)
4. **STOP and VALIDATE**: quickstart V1–V8 and V22 on a local forum
5. Deploy behind `embedded_conversations_enabled` (off by default) if ready

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → reader commenting (MVP)
3. US2 + US3 → open full discussion and members-only articles (P1 complete)
4. US4 → desk self-service (P2)
5. US5 → desk moderation (P2)
6. US6 → article feed (P2); intranet waits on T082
7. US7 → reporting and export (P3)
8. Polish, then security review gate (T099) before merge

---

## Notes

- [P] tasks are different files with no dependency on an unfinished task
- [Story] labels map each task to a spec.md user story
- Tests in each phase are written before the implementation they check
- Commit after each task or logical group
- Stop at any checkpoint to validate that story independently
- Avoid cross-story coupling beyond the dependencies listed above

---

## Decisions Taken Without Clarification

Recorded here because no one was available to answer. Each is open to redirection.

1. **Test tasks included.** The plan makes spec files deliverables and research requires regression specs; tests are placed before their implementation, not enforced as a strict TDD gate.
2. **`avatar_url` column added to `embeddable_host_readers` (T006).** FR-005 requires updating the avatar when the token supplies a changed URL, but data-model.md has no field to record the last imported URL. Adding `avatar_url` is the smallest change; data-model.md must be updated (T100).
3. **Comment services live in `app/services/embedded_comments/`** (`create.rb`, `edit.rb`, `delete.rb`, class `EmbeddedComments::…`), following research Decision 7 and quickstart's spec path, instead of the plan tree's `embedded_conversations/create_comment.rb`, `edit_comment.rb` and `delete_comment.rb`.
4. **`lib/embedded_conversations/feed_parser.rb` (T076) and `app/services/embedded_conversations/host_activity.rb` (T086)** are added. The plan puts parsing inside `poll_feed.rb` and has no activity service; the split keeps parsing free of I/O and keeps the service layer rule (CLAUDE.md).
5. **Intranet is gated (T082, T083).** The shared `FinalDestination` change waits for security review, following plan.md slice 4. Until then `feed_intranet` is not usable. This is the reading of "intranet hidden behind the flag `feed_intranet` left unavailable".
6. **Admins only for `feed_intranet`** (contracts/host-endpoints.md), which narrows FR-019 as the contract already records.
7. **Key-generation response returns 201 for both generate and rotate** (contracts/host-endpoints.md).
8. **Host page built in two steps.** US1 delivers the minimal page; US4, US6 and US7 extend it. This follows plan.md slices 1–5.
9. **Team membership check is through `group_id` only.** No new membership table (FR-023).

## Summary Counts

- Total tasks: 100
- Setup: 1 · Foundational: 14 · US1: 23 · US2: 5 · US3: 4 · US4: 17 · US5: 6 · US6: 13 · US7: 8 · Polish: 9
- Gated: T082, T083 (security review)
