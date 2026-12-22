---

description: "Task list for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (reader-token.md, embed-js-host-api.md, embed-reader-api.md, host-team-api.md), quickstart.md

**Tests**: Included. The spec does not ask for TDD in so many words, but plan.md (Technical Context → Testing, Risks & mitigations) and quickstart.md (Automated checks) name the RSpec and QUnit files that prove each story, and several requirements (SC-007, SC-008, SC-009, FR-001) can only be shown with tests. *Decision made without a stakeholder*: test tasks are generated for each story and come before the implementation in that story. Write RSpec with `.skills/discourse-writing-rspec-tests` and QUnit with `.skills/discourse-writing-js-tests`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1–US9)
- File paths are repository-relative (Rails monolith + Ember front end, see plan.md → Project Structure)
- Constrained fields are cited as `data-model.md Entity.field`. The constraint itself lives in data-model.md; tasks only state task-specific additions.

## Conventions for every task

- Business logic goes in `Service::Base` services (`.skills/discourse-service-authoring`); controllers use `run_service`.
- Authorization through Guardian (`user.guardian`); state changes only via POST/PUT/DELETE.
- Migrations follow `.skills/discourse-migration`. Site settings follow `.skills/discourse-site-settings`.
- Front end: FormKit, ui-kit primitives, BEM, Sentence-case translatable strings (`.skills/discourse-frontend-conventions`). Model `Fields` types and type tests change in the same task as the serializer (`.skills/discourse-writing-typescript`).
- Do not name plugins or libraries in core comments. Do not touch the JSON:API Kit.
- Every new behaviour is gated by `SiteSetting.embed_conversations_enabled` (FR-001).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, settings and strings every story needs.

- [X] T001 Add `gem "jwt", require: false` to `Gemfile` and run `bundle lock` so `Gemfile.lock` lists it as a direct dependency with no version change (research R2)
- [X] T002 [P] Add the four settings `embed_conversations_enabled` (bool, default false, client: true), `embed_reader_token_max_age_hours` (24, 1–168), `embed_feed_poll_minutes` (15, 5–1440) and `embed_comment_box_min_trust_level` (enum `TrustLevelSetting`, 0) under `embedding:` with `area: "embedding"` in `config/site_settings.yml` (data-model.md §10, research R19, FR-042)
- [X] T003 [P] Add site setting descriptions, staff log action names (`embed_host_team_changed`, `embed_host_settings_changed`, `embed_host_key_rotated`, `embed_commenter_list_downloaded`), iframe strings (Commenting as %{username}, Sign in to comment, Members can join this conversation, Open full discussion, Awaiting approval, New accounts can't be created right now, link-pending prompts) and the `embed_reader_link` email template in `config/locales/server.en.yml`
- [X] T004 [P] Add client strings for the host page, host list, user-menu **Embedding** item, `/embed-link` page and new admin host form fields in `config/locales/client.en.yml`
- [X] T005 [P] Add `sso_key` to `config.filter_parameters` in `config/initializers/100-logging.rb` (or the initializer that already filters `key`) so key values never reach logs (research R4, FR-029)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, token/session primitives, guardian helper, logging, routes and the iframe plumbing that every story uses.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Migrations (load `.skills/discourse-migration` first; timestamps after `20261127183845`)

- [X] T006 Create `db/migrate/20261212000001_add_conversation_columns_to_embeddable_hosts.rb` adding `data-model.md EmbeddableHost.team_group_id` (indexed), `EmbeddableHost.comments_enabled`, `EmbeddableHost.sign_in_url`, `EmbeddableHost.feed_url`, `EmbeddableHost.intranet`, `EmbeddableHost.allowed_feed_hostnames`, `EmbeddableHost.sso_key_ciphertext`, `EmbeddableHost.sso_key_id` (unique partial index where not null), `EmbeddableHost.sso_key_created_at`, `EmbeddableHost.previous_sso_key_ciphertext`, `EmbeddableHost.previous_sso_key_id` (unique partial index where not null), `EmbeddableHost.previous_sso_key_expires_at`, `EmbeddableHost.feed_checked_at`, `EmbeddableHost.feed_status`, `EmbeddableHost.feed_error`, `EmbeddableHost.feed_entries_count`, `EmbeddableHost.feed_new_topics_count`, `EmbeddableHost.feed_excerpt`
- [X] T007 [P] Create `db/migrate/20261212000002_create_embeddable_host_categories.rb` with `data-model.md EmbeddableHostCategory.embeddable_host_id` and `EmbeddableHostCategory.category_id`, bigint id, timestamps, and the indexes listed in data-model.md §2
- [X] T008 [P] Create `db/migrate/20261212000003_create_embed_reader_links.rb` with `data-model.md EmbedReaderLink.embeddable_host_id`, `EmbedReaderLink.sub`, `EmbedReaderLink.user_id`, `EmbedReaderLink.confirmed_at`, `EmbedReaderLink.request_id`, `EmbedReaderLink.confirmation_token_hash`, `EmbedReaderLink.confirmation_sent_at`, `EmbedReaderLink.last_avatar_url`, `EmbedReaderLink.last_seen_at`, timestamps, and the four indexes listed in data-model.md §3
- [X] T009 [P] Create `db/migrate/20261212000004_add_embeddable_host_id_to_topic_embeds.rb` adding nullable, indexed `data-model.md TopicEmbed.embeddable_host_id` (no backfill in the migration)
- [X] T010 [P] Create `db/migrate/20261212000005_add_managed_by_embedding_to_category_moderation_groups.rb` adding `data-model.md CategoryModerationGroup.managed_by_embedding`
- [ ] T011 Run `bin/rails db:migrate` and `RAILS_ENV=test bin/rails db:migrate` and commit the updated schema annotations on the affected models (depends on T006–T010) — **Blocked in the implementation environment** (no Ruby/PostgreSQL available): migrations were written but not run; the schema annotations on `EmbeddableHost`, `TopicEmbed` and `CategoryModerationGroup` were updated by hand from the migrations and must be regenerated with `bin/rails db:migrate`.

### Models

- [X] T012 [P] Create `app/models/embeddable_host_category.rb` (`belongs_to :embeddable_host`, `belongs_to :category`, uniqueness of `data-model.md EmbeddableHostCategory.category_id` scoped to `EmbeddableHostCategory.embeddable_host_id`)
- [X] T013 [P] Create `app/models/embed_reader_link.rb` with validations for `data-model.md EmbedReaderLink.sub` (also uniqueness scoped to `EmbedReaderLink.embeddable_host_id`) and `EmbedReaderLink.request_id` (generate 32 hex chars before validation on create), scopes `confirmed`/`pending`, `confirmed?`, and `touch_last_seen!` that writes `EmbedReaderLink.last_seen_at` at most once per hour
- [X] T014 Extend `app/models/embeddable_host.rb`: `belongs_to :team_group`, `has_many :embeddable_host_categories`/`:allowed_categories`/`:embed_reader_links`/`:topic_embeds` per data-model.md §1 Associations; validations for `data-model.md EmbeddableHost.sign_in_url`, `EmbeddableHost.feed_url` (including the hostname rule) and `EmbeddableHost.allowed_feed_hostnames`; helpers `host_hostname`, `sso_key_valid_ids(now)`, `feed_due?(now)`, `commenting_available?`, `category_options_for(guardian)` exactly as data-model.md §1 Derived rules; key helpers `generate_sso_key!` that writes `EmbeddableHost.sso_key_ciphertext`, `EmbeddableHost.sso_key_id`, `EmbeddableHost.sso_key_created_at` and moves the current key into `EmbeddableHost.previous_sso_key_ciphertext`, `EmbeddableHost.previous_sso_key_id`, `EmbeddableHost.previous_sso_key_expires_at` per the key state transitions, returning the plaintext once; `sso_key_for(key_id)` that decrypts via `Embed::KeyCipher` and returns nil when decryption fails (depends on T012, T013, T016)
- [X] T015 [P] Add `has_many :team_embeddable_hosts` (`dependent: :nullify`) to `app/models/group.rb`, `has_many :embed_reader_links, dependent: :delete_all` to `app/models/user.rb`, `has_many :embeddable_host_categories, dependent: :delete_all` to `app/models/category.rb`, and `belongs_to :embeddable_host, optional: true` to `app/models/topic_embed.rb`; make `TopicEmbed.import` set `data-model.md TopicEmbed.embeddable_host_id` from `EmbeddableHost.record_for_url(url)` (reporting only, never used for ownership)

### Token, session and key primitives

- [X] T016 [P] Create `lib/embed/key_cipher.rb`: `Embed::KeyCipher.encrypt/decrypt` with `ActiveSupport::MessageEncryptor` (aes-256-gcm) keyed by `Rails.application.key_generator.generate_key("embeddable-host-sso-key", 32)`; `decrypt` returns nil on `InvalidMessage` (research R4)
- [X] T017 [P] Create `lib/embed/reader_token.rb`: `Embed::ReaderToken.verify(jwt)` returning a result object (`host`, `claims`, `key_id`, `expires_at`) or failure, following contracts/reader-token.md "Verification order" (host by `kid` or unique `host` claim, current then in-grace previous key, HS256 only, required claims, 30 s leeway, max age from `embed_reader_token_max_age_hours`, `sub` 1–255, valid `email`, `name` ≤ 255, `avatar_url` absolute http(s) ≤ 1000); log detailed reasons at `info` without the token (research R2, R3)
- [X] T018 [P] Create `lib/embed/session_token.rb`: `Embed::SessionToken.issue(host:, sub:, user_id:, key_id:, token_exp:)` and `.resolve(string)` carrying `data-model.md Embed session.host_id`, `Embed session.sub`, `Embed session.user_id`, `Embed session.key_id` and `Embed session.exp`; `resolve` applies every validity check in data-model.md §4 on each call and returns `[host, user, link]` or nil (research R18, FR-010)
- [X] T019 [P] Create `lib/embed/reader_guardian.rb`: `Embed::ReaderGuardian < Guardian` built with `(user, host:)`, overriding only `can_create_post_in_topic?` as described in research R8; add `Embed.topic_belongs_to_host?(topic, host)` helper using `EmbeddableHost.record_for_url(topic.topic_embed.embed_url)` (FR-014, FR-015)

### Authorization, logging, routes

- [X] T020 [P] Create `lib/guardian/embeddable_host_guardian.rb` with `can_manage_embeddable_host?(host)` (feature on and (admin or member of `host.team_group`)) and `can_edit_embeddable_host_admin_fields?` (admin), and include it in `lib/guardian.rb` (contracts/host-team-api.md Authorization)
- [X] T021 [P] Add `embed_host_team_changed: 141`, `embed_host_settings_changed: 142`, `embed_host_key_rotated: 143`, `embed_commenter_list_downloaded: 144` to `UserHistory.actions` and `staff_actions` in `app/models/user_history.rb` (data-model.md §9)
- [X] T022 [P] Add `log_embed_host_team_changed`, `log_embed_host_settings_changed`, `log_embed_host_key_rotated`, `log_embed_commenter_list_downloaded` to `app/services/staff_action_logger.rb`, recording only the `details` listed in data-model.md §9 (never key material)
- [X] T023 Add routes in `config/routes.rb`: `/embed/conversation/session` (POST), `/embed/conversation/comments` (GET, POST), `/embed/conversation/comments/:post_id` (PUT, DELETE), `/embed/conversation/link_request/email` (POST), `/embed/conversation/handoff` (POST), `/embed/conversation/handoff/:nonce` (GET, POST), `/embed-link/:request_id` (GET, html + json), `/embed-link/:request_id/confirm` (PUT), `/embedding/hosts` (GET), `/embedding/hosts/:id` (GET, PUT), `/embedding/hosts/:id/key` (POST), `/embedding/hosts/:id/feed_check` (POST), `/embedding/hosts/:id/report` (GET), `/embedding/hosts/:id/commenters` (GET csv)
- [X] T024 Create `app/controllers/embed_conversations_controller.rb` skeleton: embed specifics as in contracts/embed-reader-api.md (skip `check_xhr`, `preload_json`, `verify_authenticity_token` for iframe actions only; remove `X-Frame-Options`), `404` when the feature is off, `Cache-Control: no-store, private` + `Vary: Discourse-Embed-Session` on every response, and a `current_embed_reader` helper reading the `Discourse-Embed-Session` header through `Embed::SessionToken.resolve` that never consults `current_user`
- [X] T025 Bypass the anonymous cache when `HTTP_DISCOURSE_EMBED_SESSION` is present in `Middleware::AnonymousCache::Helper#no_cache_bypass` in `lib/middleware/anonymous_cache.rb` (research R6)

### Iframe plumbing (shared by US1, US2, US3, US4, US8)

- [X] T026 Render a `<div class="embed-conversation" data-*>` mount point (sign-in URL with `{return_url}` filled, commenting flag, embed URL, topic id, server-translated strings) and load `embed-conversation.js` from `app/views/embed/comments.html.erb` and `app/views/layouts/embed.html.erb`, only when `embed_conversations_enabled` is on, so the output is byte-for-byte unchanged when it is off (research R5, FR-001)
- [X] T027 Create `frontend/discourse/scripts/js/embed-conversation.js` skeleton: posts `discourse-embed-ready` `{conversations: true}` to the referer origin, accepts `discourse-embed-config` only from `window.parent` with the referer origin (any origin when `embed_any_origin`), keeps state in memory only, and exposes a `fetchWithSession` helper that adds the `Discourse-Embed-Session` header (contracts/embed-js-host-api.md Messages)
- [X] T028 Extend `public/javascripts/embed.js` with `readerToken`, `getReaderToken`, `onSignInRequested`: reply to `discourse-embed-ready` with `discourse-embed-config` `{token, hasSignInCallback}` targeted at the `discourseUrl` origin, never put the token in the iframe URL, and re-call `getReaderToken()` on `discourse-reader-token-expired` (contracts/embed-js-host-api.md)
- [X] T029 [P] Make `frontend/discourse/scripts/js/embed-application.js` expose a resize function that `embed-conversation.js` calls after swapping content (`discourse-resize`)
- [X] T030 [P] Add `.embed-conversation` BEM blocks (`__composer`, `__teaser`, `__sign-in`, `__reader`, `__error`, `__pending`) in `app/assets/stylesheets/embed.scss`

### Foundational tests and fabricators

- [X] T031 [P] Create `spec/fabricators/embed_reader_link_fabricator.rb` and extend `spec/fabricators/embeddable_host_fabricator.rb` with a `:with_sso_key` trait (or transient) that calls `generate_sso_key!`
- [X] T032 [P] Model specs in `spec/models/embeddable_host_spec.rb` (URL and hostname validations, `sso_key_valid_ids`, `feed_due?`, `commenting_available?`, `category_options_for`, key state transitions) and `spec/models/embed_reader_link_spec.rb`
- [X] T033 [P] Lib specs in `spec/lib/embed/key_cipher_spec.rb`, `spec/lib/embed/reader_token_spec.rb` (alg `none`/RS256 refused, wrong host, missing claims, expired, `exp - iat` over max, `kid` selection, ambiguous host refused, previous key inside and after grace) and `spec/lib/embed/session_token_spec.rb` (key rotated out, link unconfirmed, user anonymized, feature off)
- [X] T034 [P] Spec in `spec/lib/middleware/anonymous_cache_spec.rb` that a GET with `Discourse-Embed-Session` is neither stored nor served from the cache
- [X] T035 [P] Regression guard: extend `spec/requests/embed_controller_spec.rb` to assert that with the feature off `GET /embed/comments` HTML has no conversation mount point and all existing examples pass unchanged (FR-001, US2 #3)

**Checkpoint**: Foundation ready. User story phases can start.

---

## Phase 3: User Story 1 - Signed-in host reader comments under an article (Priority: P1) 🎯 MVP

**Goal**: A reader signed in on the host site sees "Commenting as **username**" and posts a comment that appears right away, attributed to their (auto-created) forum account.

**Independent Test**: Host with a key and commenting on; load an article with a valid token for a new email; post a comment; it appears in the iframe and on the forum topic, attributed to the new account (quickstart V1–V4).

### Tests for User Story 1

- [X] T036 [P] [US1] Service spec `spec/services/embed/resolve_reader_spec.rb`: new email creates an active, confirmed account with suggested unique username and a confirmed link; same `(host, sub)` resolves to the same user; registrations closed / `invite_only` keep the reader a visitor; staged user is unstaged and linked; avatar job enqueued only when `avatar_url` changes
- [X] T037 [P] [US1] Service spec `spec/services/embed/create_comment_spec.rb`: post created through `PostCreator` with `Embed::ReaderGuardian`; category create permission waived only for this host's article; length, rate limit, watched words and approval queue apply; topic of another host, PM, closed or deleted topic refused
- [X] T038 [P] [US1] Request spec `spec/requests/embed_conversations_controller_spec.rb` (session + comments create): invalid tokens give `state: visitor` with no user created (US1 #5); commenting off gives no comment box and `403` on POST (US1 #6); trust level below `embed_comment_box_min_trust_level` gives `can_comment: false`; POST returns `201` with the refreshed fragment containing the new comment (FR-017); responses carry `no-store`; response never contains an email
- [X] T039 [P] [US1] Job spec `spec/jobs/import_embed_reader_avatar_spec.rb`: calls `UserAvatar.import_url_for_user` with standard SSRF protection and skips unreachable/private URLs

### Implementation for User Story 1

- [X] T040 [P] [US1] Create `app/jobs/regular/import_embed_reader_avatar.rb` that imports the avatar via `UserAvatar.import_url_for_user` (never inside the intranet scope) and stores `data-model.md EmbedReaderLink.last_avatar_url` on success (FR-009)
- [X] T041 [US1] Create `app/services/embed/resolve_reader.rb` for the confirmed-link, new-account and staged-user branches of research R15/R16 (user created via `UserNameSuggester.suggest`, active, confirmed email, respecting `allow_new_registrations`, `invite_only`, `must_approve_users`); creates the link with `data-model.md EmbedReaderLink.confirmed_at` set; never changes the email of an already-linked account; returns `link_pending` for an existing real account as a stub until US4 (depends on T040)
- [X] T042 [US1] Create `app/services/embed/create_reader_session.rb`: verify the token with `Embed::ReaderToken`, check `embed_url` resolves to the same host (research R3), require `commenting_available?`, call `Embed::ResolveReader`, issue the session with `Embed::SessionToken`, and return the `state`/`reason`/`reader` payload of contracts/embed-reader-api.md `POST /embed/conversation/session` (depends on T041)
- [X] T043 [US1] Create `app/services/embed/create_comment.rb`: resolve the topic from `embed_url` or `topic_id`, require `Embed.topic_belongs_to_host?`, check `embed_comment_box_min_trust_level`, and create the post with `PostCreator` using `Embed::ReaderGuardian` (FR-014, FR-015, FR-016); return post or pending post
- [X] T044 [US1] Create the personalized fragment `app/views/embed/_conversation_comments.html.erb` (reader header "Commenting as **username**", posts limited by `embed_post_limit` with users preloaded, own pending posts shown as "Awaiting approval", composer `<textarea>` when `can_comment`) and a builder method that returns the JSON of `GET /embed/conversation/comments` in contracts/embed-reader-api.md
- [X] T045 [US1] Implement `session`, `comments` (GET) and `comments` (POST) actions in `app/controllers/embed_conversations_controller.rb` with rate limit 30/min per IP per host on `session`, status codes and error shape from contracts/embed-reader-api.md, `201` (or `200` when queued) with the refreshed fragment (depends on T042–T044)
- [X] T046 [US1] In `frontend/discourse/scripts/js/embed-conversation.js`: on `discourse-embed-config` with a token, POST `/embed/conversation/session`, keep the session in memory, GET the personalized fragment and swap it in, wire the composer submit to POST comments and swap in the returned fragment, show validation/rate-limit errors inline, post `discourse-reader-token-expired` on `401`, and resize after every swap
- [X] T047 [US1] Make `EmbedController#comments` in `app/controllers/embed_controller.rb` send `discourse_expires_in 1.minute` only when `current_user` is nil and `Cache-Control: private, no-store` otherwise (research R6, FR-021)

**Checkpoint**: A new reader can sign in through a token and comment (MVP).

---

## Phase 4: User Story 2 - Visitor is invited to sign in (Priority: P1)

**Goal**: Visitors see today's comments plus **Sign in to comment**, which goes to the host's sign-in URL or calls the host page callback.

**Independent Test**: Load an article without a token: comments as today plus the button linking to the sign-in URL; with `onSignInRequested` the callback fires and nothing navigates; with the feature off the HTML matches the pre-feature output (quickstart V5).

### Tests for User Story 2

- [X] T048 [P] [US2] Request spec in `spec/requests/embed_controller_spec.rb`: with the feature on and a sign-in URL, the visitor HTML contains a `target="_top"` `rel="noopener"` **Sign in to comment** link with `{return_url}` replaced by the encoded article URL; no button when the host has no sign-in URL; feature off ignores any token and renders no button
- [X] T049 [P] [US2] System spec `spec/system/embed_conversation_visitor_spec.rb` (with a host page fixture under `spec/fixtures/embed/`): pressing the button calls `onSignInRequested` when provided (no navigation) and navigates the top window otherwise

### Implementation for User Story 2

- [X] T050 [US2] Render the **Sign in to comment** link in the visitor mount point in `app/views/embed/comments.html.erb` from `data-model.md EmbeddableHost.sign_in_url`, adding only the `{return_url}` substitution (URL-encoded article URL) and rendering nothing when the URL is blank
- [X] T051 [US2] In `frontend/discourse/scripts/js/embed-conversation.js`, intercept the button when `hasSignInCallback` is true and post `discourse-sign-in-requested`; in `public/javascripts/embed.js` call `DiscourseEmbed.onSignInRequested()` on that message
- [X] T052 [US2] In `frontend/discourse/scripts/js/embed-conversation.js`, show the visitor reason messages (`registrations_closed`, `commenting_disabled`) returned by the session exchange without exposing any detail about emails

**Checkpoint**: US1 and US2 both work; the embed is unchanged when the feature is off.

---

## Phase 5: User Story 3 - Members-only articles keep members-only comments (Priority: P1)

**Goal**: Topics in read-restricted categories show content only to readers whose linked account can read them; everyone else sees "N comments — Members can join this conversation"; personalized views are never cached.

**Independent Test**: Topic in a category readable only by one group; load as visitor, non-member reader, member reader; check what each sees and that personalized responses are `no-store` (quickstart V6).

### Tests for User Story 3

- [X] T053 [P] [US3] Request spec in `spec/requests/embed_controller_spec.rb`: feature on + restricted topic renders the teaser with count and no author names, excerpts or post ids for visitors and for cookie users without access; the visitor teaser is cacheable, cookie-user responses are `private, no-store`; feature off still renders `embed_error`
- [X] T054 [P] [US3] Request spec in `spec/requests/embed_conversations_controller_spec.rb`: non-member reader gets `members_only: true` and the teaser; member sees comments and composer; adding/removing the member from the group changes the next response (FR-020); POST comment to the restricted topic as non-member returns `403` (US3 #5); a member's response is not served to a visitor afterwards (US3 #3, SC-007)

### Implementation for User Story 3

- [X] T055 [P] [US3] Create `app/views/embed/_conversation_teaser.html.erb` showing only "%{count} comments — Members can join this conversation" with `count = max(topic.posts_count - 1, 0)` (research R7)
- [X] T056 [US3] In `app/controllers/embed_controller.rb#comments`, when the feature is on and the viewer cannot `can_see?` the topic, render the teaser instead of `embed_error` (research R7)
- [X] T057 [US3] In the fragment builder and `comments` actions of `app/controllers/embed_conversations_controller.rb`, evaluate `Embed::ReaderGuardian#can_see?(topic)` on every request (no cross-request memo) and return the teaser with `members_only: true`, `can_comment: false` when it fails; ensure `Embed::CreateComment` refuses with `403` in the same case

**Checkpoint**: Members-only content never reaches non-members by any route.

---

## Phase 6: User Story 4 - One identity across embed and forum (Priority: P2)

**Goal**: Readers whose email matches an existing account link to it only after the owner confirms; **Open full discussion** opens the topic signed in as that account, never for staff or restricted accounts.

**Independent Test**: Token with an existing member's email → `link_pending`, no new user; confirm via email; reload → signed in as that member; **Open full discussion** signs in as the member; an admin-linked reader is sent to `/login` (quickstart V7, V8).

### Tests for User Story 4

- [X] T058 [P] [US4] Service specs `spec/services/embed/request_link_confirmation_spec.rb` and `spec/services/embed/confirm_reader_link_spec.rb`: pending link for existing email (no second account, also for staff/admin, SC-006), email rate limit 3/hour per link, token expiry 24 h, confirm by token or by same-user forum session, wrong user refused, confirm does not sign in
- [X] T059 [P] [US4] Service specs `spec/services/embed/create_handoff_spec.rb` and `spec/services/embed/consume_handoff_spec.rb`: nonce single use and 60 s TTL; refusal for staff, admin, moderator, suspended, silenced, inactive, unapproved, anonymized accounts
- [X] T060 [P] [US4] Request spec in `spec/requests/embed_conversations_controller_spec.rb` for `link_request/email` (always `204`), `handoff` POST, handoff GET/POST (CSRF-protected, `log_on_user`, redirect to topic, `/login` on invalid nonce) and `/embed-link/:request_id(.json)` + `confirm` (`404` for anyone except the link's user or a valid token; no email in JSON); a later token with a different email keeps the link and the account email (US4 #5)
- [X] T061 [P] [US4] QUnit acceptance test `frontend/discourse/tests/acceptance/embed-link-test.gjs` for the confirmation page (shows host name, confirm button, confirmed state)

### Implementation for User Story 4

- [X] T062 [US4] Extend `app/services/embed/resolve_reader.rb` with the existing-real-account branch: create a pending link (`data-model.md EmbedReaderLink.confirmed_at` null, `EmbedReaderLink.request_id`) and return `link_pending` with `link_request` (FR-007, FR-008)
- [X] T063 [P] [US4] Create `app/services/embed/request_link_confirmation.rb`: re-verify the token resolves to the same `(host, sub)`, rate limit 3/hour per link and 10/hour per IP, store SHA256 in `data-model.md EmbedReaderLink.confirmation_token_hash` and time in `EmbedReaderLink.confirmation_sent_at`, send the email
- [X] T064 [P] [US4] Add the `embed_reader_link` email to `app/mailers/user_notifications.rb` (sent to the account's primary email, links to `/embed-link/:request_id?token=…`)
- [X] T065 [P] [US4] Create `app/services/embed/confirm_reader_link.rb`: accept a same-user forum session or a valid unexpired token, set `data-model.md EmbedReaderLink.confirmed_at`, clear `EmbedReaderLink.confirmation_token_hash`, never sign in
- [X] T066 [P] [US4] Create `app/services/embed/create_handoff.rb` (Redis nonce of 64 hex chars storing `{user_id, topic_id, host_id}`, 60 s, rate limit 10/min per user; returns `/login?return_path=…` URL for ineligible accounts) and `app/services/embed/consume_handoff.rb` (single-use consume, re-check eligibility per research R17)
- [X] T067 [US4] Create `app/views/embed/handoff.html.erb` (minimal first-party page, CSRF-protected auto-submitting form) and implement `link_request_email`, `handoff`, `handoff_show`, `handoff_consume`, `embed_link_show`, `embed_link_confirm` actions in `app/controllers/embed_conversations_controller.rb`, keeping CSRF on the first-party actions (depends on T062–T066)
- [X] T068 [P] [US4] Create Ember route `frontend/discourse/app/routes/embed-link.js`, template `frontend/discourse/app/templates/embed-link.gjs` (ui-kit `DButton`, Sentence-case strings) and register it in `frontend/discourse/app/routes/app-route-map.js`
- [X] T069 [US4] In `frontend/discourse/scripts/js/embed-conversation.js`: render the link-pending prompt with **Email me a confirmation link** (POST `link_request/email`) and **I'm signed in to the forum** (opens `confirm_url`); add **Open full discussion** that POSTs `handoff` and opens the URL with `window.open(url, "_blank", "noopener")`

**Checkpoint**: Existing members get one identity across embed and forum without account takeover.

---

## Phase 7: User Story 5 - Host team sets up and runs its host (Priority: P2)

**Goal**: Admins name a host team; team members manage key, commenting, URLs and category on a first-party host page reached from the user menu, all logged.

**Independent Test**: As admin, name a group as team; as a non-staff member, open the host page and change each setting; changes take effect and are logged; non-members get 404; team member cannot change `intranet` (quickstart setup steps 2–4, V9).

### Tests for User Story 5

- [X] T070 [P] [US5] Service specs `spec/services/embeddable_host/update_settings_spec.rb`, `spec/services/embeddable_host/rotate_key_spec.rb` and `spec/services/embeddable_host/update_admin_fields_spec.rb`: allow-listed keys only (admin keys → refused), URL and category option validation, logging of field names, key shown once, previous key valid 1 h, automatic groups refused as team
- [X] T071 [P] [US5] Request spec `spec/requests/embedding_hosts_controller_spec.rb`: `404` for non-members and when the feature is off; team member and admin access; `PUT` with `intranet` returns `403` and leaves it unchanged; key response `201` with `no-store` and never shown again in `GET`; serializer has no key material
- [X] T072 [P] [US5] Request spec additions in `spec/requests/admin/embeddable_hosts_controller_spec.rb` for `team_group_id`, `intranet`, `allowed_category_ids`, `allowed_feed_hostnames` and `embed_host_team_changed` logging
- [X] T073 [P] [US5] System spec `spec/system/embedding_host_page_spec.rb` with page object `spec/system/page_objects/pages/embedding_host.rb`: user menu **Embedding** item, generate key reveal, toggle commenting, set URLs, change category
- [X] T074 [P] [US5] QUnit acceptance tests `frontend/discourse/tests/acceptance/embedding-host-test.gjs` (host page) and `frontend/discourse/tests/acceptance/admin-embedding-host-form-test.gjs` (new admin fields)

### Implementation for User Story 5

- [X] T075 [P] [US5] Create `app/services/embeddable_host/update_admin_fields.rb` for `data-model.md EmbeddableHost.team_group_id` (adds: non-automatic groups only, research R22), `EmbeddableHost.intranet`, `EmbeddableHost.allowed_feed_hostnames` and the allowed categories (`EmbeddableHostCategory.category_id` rows), logging `embed_host_team_changed`
- [X] T076 [P] [US5] Create `app/services/embeddable_host/update_settings.rb` for `data-model.md EmbeddableHost.comments_enabled`, `EmbeddableHost.sign_in_url`, `EmbeddableHost.feed_url` and the host's `category_id` (must be in `category_options_for`), refusing any admin-only key, logging `embed_host_settings_changed` with changed field names
- [X] T077 [P] [US5] Create `app/services/embeddable_host/rotate_key.rb` calling `generate_sso_key!`, rate limited 5/hour per host, logging `embed_host_key_rotated` with kind and new key id only
- [X] T078 [US5] Extend `app/controllers/admin/embeddable_hosts_controller.rb` to permit and pass the four admin keys to `EmbeddableHost::UpdateAdminFields`, and extend `app/serializers/embeddable_host_serializer.rb` with `team_group_id`, `team_group_name`, `intranet`, `allowed_category_ids`, `allowed_feed_hostnames`, `comments_enabled`, `sign_in_url`, `feed_url`, `key_present` (no key material); update `EmbeddingFields` in `frontend/discourse/admin/models/embedding.ts` and its type test in `frontend/discourse/type-tests/models/admin-content-test.ts` in the same change
- [X] T079 [US5] Create `app/serializers/embeddable_host_team_serializer.rb` with the explicit allow-list in contracts/host-team-api.md `GET /embedding/hosts/:id.json` (feed_status may be nil until US7)
- [X] T080 [US5] Create `app/controllers/embedding_hosts_controller.rb` with `index`, `show`, `update`, `create_key` using `can_manage_embeddable_host?` (404 otherwise) and `run_service` (depends on T075–T079)
- [X] T081 [US5] Add `embedding_hosts` (`[{id, host}]`, only when the feature is on and non-empty) to `app/serializers/current_user_serializer.rb`; update `UserFields` in `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts`
- [X] T082 [P] [US5] Extend `frontend/discourse/admin/components/admin-embedding-host-form.gjs` (FormKit) with Host team (group chooser), Intranet host toggle, Allowed categories (multi category chooser), Extra feed hostnames, and a warning when a team is set while `enable_category_group_moderation` is off
- [X] T083 [P] [US5] Create routes `frontend/discourse/app/routes/embedding.js`, `frontend/discourse/app/routes/embedding-index.js`, `frontend/discourse/app/routes/embedding-host.js` and templates `frontend/discourse/app/templates/embedding.gjs`, `frontend/discourse/app/templates/embedding/index.gjs`, `frontend/discourse/app/templates/embedding/host.gjs` (ui-kit `DPageHeader`), registered in `frontend/discourse/app/routes/app-route-map.js` as `/embedding/hosts` and `/embedding/hosts/:id`
- [X] T084 [P] [US5] Create `frontend/discourse/app/components/embedding-host/settings-form.gjs` (FormKit: commenting toggle, sign-in URL, feed URL, category select from `category_options`; Intranet host shown read-only unless `can_edit_admin_fields`)
- [X] T085 [P] [US5] Create `frontend/discourse/app/components/embedding-host/key-panel.gjs` (key id and created date, generate/rotate with confirm dialog, one-time reveal with copy, "regenerate key" message when the key cannot be decrypted)
- [X] T086 [US5] Add the **Embedding** item to `frontend/discourse/app/components/user-menu/profile-tab-content.gjs` when `currentUser.embedding_hosts` is non-empty (single host → host page, several → list)

**Checkpoint**: Host teams can set up their host without a forum admin.

---

## Phase 8: User Story 6 - Host team moderates comments under its articles (Priority: P2)

**Goal**: The host team becomes a category moderation group for the host's category, following category changes, removed only when it was granted by embedding, with no private data shown.

**Independent Test**: Team + category; flag a comment; non-staff team member handles it from `/review`; action logged; moving category moves the grant; no email/IP in review or user card JSON (quickstart V10, V11).

### Tests for User Story 6

- [X] T087 [P] [US6] Service spec `spec/services/embeddable_host/sync_team_moderation_spec.rb`: reconciliation invariant from data-model.md §8 on team set/cleared, category change, host destroyed, group destroyed, two hosts sharing team and category, manual row never removed or flipped
- [X] T088 [P] [US6] Request specs (in `spec/requests/reviewables_controller_spec.rb` or a new `spec/requests/embedding_host_moderation_spec.rb`): non-staff team member sees and handles a flag in the host category with `enable_category_group_moderation` on; review item and user card JSON contain no `email`, `secondary_emails` or `ip_address` (FR-040, SC-008); team member cannot moderate another category (SC-009)

### Implementation for User Story 6

- [X] T089 [US6] Create `app/services/embeddable_host/sync_team_moderation.rb` that reconciles affected `(group_id, category_id)` pairs using `data-model.md CategoryModerationGroup.managed_by_embedding` per the invariant in data-model.md §8 (research R9)
- [X] T090 [US6] Call `EmbeddableHost::SyncTeamModeration` with old and new pairs from `app/services/embeddable_host/update_admin_fields.rb` (team change), `app/services/embeddable_host/update_settings.rb` (category change), host create/update/destroy in `app/controllers/admin/embeddable_hosts_controller.rb`, and group destroy (`after_destroy` hook in `app/models/group.rb` or `app/models/embeddable_host.rb` after nullify)
- [X] T091 [US6] Add `moderation_enabled` (mirrors `enable_category_group_moderation`) to `app/serializers/embeddable_host_team_serializer.rb` and show an explanatory notice on `frontend/discourse/app/templates/embedding/host.gjs` when it is false

**Checkpoint**: Teams moderate only their host's category with no privacy leaks.

---

## Phase 9: User Story 7 - New articles get topics from the host's feed (Priority: P3)

**Goal**: The forum polls the host's RSS/Atom/sitemap feed, creates topics for new on-host entries, updates changed ones, and shows the last check result; intranet fetches are admin-granted and hostname-scoped.

**Independent Test**: Feed with three on-host and one off-host entry; run a check; three topics created, off-host skipped, host page shows time, status, entry count, escaped excerpt; oversized feed refused; private address refused unless intranet (quickstart V12, V13).

### Tests for User Story 7

- [X] T092 [P] [US7] Lib spec `spec/lib/embed/feed_parser_spec.rb` (RSS 2.0, Atom 1.0, sitemap with `lastmod`, unsupported format, malformed XML, duplicates)
- [X] T093 [P] [US7] Lib spec additions in `spec/lib/final_destination/ssrf_detector_spec.rb` for `with_scoped_internal_hosts` (exact hostname only, case-insensitive, thread-local, cleared after the block, redirect to another host still refused)
- [X] T094 [P] [US7] Service spec `spec/services/embeddable_host/poll_feed_spec.rb` (100 new entries cap, off-host skipped, changed entry updates first post, 5 MB cap, timeout, refused address, intranet bypass only for host hostname and never for `allowed_feed_hostnames`, result columns stored) and job specs `spec/jobs/poll_embeddable_host_feed_spec.rb`, `spec/jobs/poll_embeddable_host_feeds_spec.rb` (only due hosts, nothing when feature off)

### Implementation for User Story 7

- [X] T095 [P] [US7] Add `SSRFDetector.with_scoped_internal_hosts(hostnames) { }` (thread-local) and consult it in `host_bypasses_checks?` in `lib/final_destination/ssrf_detector.rb` (research R11)
- [X] T096 [P] [US7] Create `lib/embed/feed_parser.rb` returning `[{url, title, content, updated_at}]` for RSS 2.0/Atom 1.0 (`RSS::Parser.parse(body, false)`) and sitemaps (Nokogiri `loc` + `lastmod`), raising a typed error for unsupported formats
- [X] T097 [US7] Create `app/services/embeddable_host/poll_feed.rb` per research R10: `FinalDestination` fetch with `validate_uri`, 5 redirects, 5 MB streaming cap, wrapped in the SSRF scope only when `data-model.md EmbeddableHost.intranet` and only for the host's own hostname; keep on-host, de-duplicated entries up to 100 new; `TopicEmbed.import` (or enqueue `Jobs::RetrieveTopic` with `no_throttle` for content-less sitemap entries, inside the same intranet scope rule); store `EmbeddableHost.feed_checked_at`, `EmbeddableHost.feed_status`, `EmbeddableHost.feed_error`, `EmbeddableHost.feed_entries_count`, `EmbeddableHost.feed_new_topics_count`, `EmbeddableHost.feed_excerpt` (depends on T095, T096)
- [X] T098 [US7] Apply the same intranet SSRF scope rule to article retrieval for intranet hosts in `app/models/topic_embed.rb` (`find_remote`/`import_remote`) and `lib/topic_retriever.rb`
- [X] T099 [P] [US7] Create `app/jobs/regular/poll_embeddable_host_feed.rb` (per-host `DistributedMutex`, low priority queue, calls `EmbeddableHost::PollFeed`) and `app/jobs/scheduled/poll_embeddable_host_feeds.rb` (`every 1.minute`, enqueues hosts where `feed_due?`, skips when the feature is off)
- [X] T100 [US7] Add `feed_check` action to `app/controllers/embedding_hosts_controller.rb` (`204`, `422` without feed URL, rate limit 1/min per host) and `feed_status` to `app/serializers/embeddable_host_team_serializer.rb`
- [X] T101 [P] [US7] Create `frontend/discourse/app/components/embedding-host/feed-status.gjs` (time, status or error, entries, new topics, excerpt in a `<pre>` with `{{}}` escaping, **Check now** button) and render it on `frontend/discourse/app/templates/embedding/host.gjs`

**Checkpoint**: New articles get topics from the feed without first visits.

---

## Phase 10: User Story 8 - Readers edit and delete their own comments (Priority: P3)

**Goal**: Readers edit and delete their own embedded comments within forum limits.

**Independent Test**: Post, edit, delete own comment; another reader's post or one past the edit window returns `403` (quickstart V14).

### Tests for User Story 8

- [X] T102 [P] [US8] Service specs `spec/services/embed/update_comment_spec.rb` and `spec/services/embed/destroy_comment_spec.rb` (own post, other's post refused, edit window, topic of another host refused)
- [X] T103 [P] [US8] Request spec additions in `spec/requests/embed_conversations_controller_spec.rb` for `PUT`/`DELETE /embed/conversation/comments/:post_id` (`200` with refreshed `html`, `403`, `404`)

### Implementation for User Story 8

- [X] T104 [P] [US8] Create `app/services/embed/update_comment.rb` (`PostRevisor` with `Embed::ReaderGuardian`, `can_edit_post?`, host ownership check)
- [X] T105 [P] [US8] Create `app/services/embed/destroy_comment.rb` (`PostDestroyer` with `Embed::ReaderGuardian`, `can_delete?`, host ownership check)
- [X] T106 [US8] Add `update_comment` and `destroy_comment` actions to `app/controllers/embed_conversations_controller.rb` returning `200` with the refreshed fragment, and show edit/delete controls on the reader's own posts in `app/views/embed/_conversation_comments.html.erb` (depends on T104, T105)
- [X] T107 [US8] Wire inline edit (textarea swap) and delete (confirm) for own posts in `frontend/discourse/scripts/js/embed-conversation.js`, swapping in the returned fragment and resizing

**Checkpoint**: Readers manage their own comments.

---

## Phase 11: User Story 9 - Host reporting and commenter list (Priority: P3)

**Goal**: Host page shows 30-day comments per article and active commenters; team downloads a privacy-safe commenter CSV.

**Independent Test**: Comments from several readers; host page counts correct; CSV header exactly as specified, no emails/IPs, download logged (quickstart V15).

### Tests for User Story 9

- [X] T108 [P] [US9] Service specs `spec/services/embeddable_host/report_spec.rb` and `spec/services/embeddable_host/export_commenters_spec.rb` (exact column order, one row per confirmed link with posts in period, `sub` included, formula-injection escaping, no email/IP values, 366-day max range, invalid dates)
- [X] T109 [P] [US9] Request spec additions in `spec/requests/embedding_hosts_controller_spec.rb` for `report.json` and `commenters.csv` (`Content-Disposition`, `400` on bad dates, rate limit, `embed_commenter_list_downloaded` logged, `404` for non-members)
- [X] T110 [P] [US9] Job spec `spec/jobs/backfill_topic_embed_hosts_spec.rb`

### Implementation for User Story 9

- [X] T111 [P] [US9] Create `app/jobs/regular/backfill_topic_embed_hosts.rb` that fills `data-model.md TopicEmbed.embeddable_host_id` with `find_each`, and enqueue it when `embed_conversations_enabled` is first turned on (`DiscourseEvent :site_setting_changed` handler in `config/initializers/` or the existing site-setting change hook)
- [X] T112 [P] [US9] Create `app/services/embeddable_host/report.rb` (aggregate SQL over posts ⨝ topic_embeds by `embeddable_host_id`, post_number > 1, regular, not deleted, last 30 days; top 50 articles and distinct active commenters; research R12)
- [X] T113 [P] [US9] Create `app/services/embeddable_host/export_commenters.rb` producing the CSV columns from contracts/host-team-api.md joined via `data-model.md EmbedReaderLink.embeddable_host_id` and `EmbedReaderLink.user_id` (confirmed links only), escaping formula cells, logging `embed_commenter_list_downloaded` (research R14, FR-039, FR-040)
- [X] T114 [US9] Add `report` and `commenters` actions to `app/controllers/embedding_hosts_controller.rb` (rate limit 10/hour per user on CSV) (depends on T112, T113)
- [X] T115 [P] [US9] Create `frontend/discourse/app/components/embedding-host/report.gjs` (active commenters, comments-per-article table, period picker and CSV download link) and render it on `frontend/discourse/app/templates/embedding/host.gjs`

**Checkpoint**: All user stories are independently functional.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Rollout, documentation, verification across stories.

- [X] T116 [P] Create `app/services/problem_check/embeddable_host_teams.rb` (priority low; fires when hosts exist and none has a team; links to `/admin/customize/embedding`), register it, add its message to `config/locales/server.en.yml`, and add `spec/services/problem_check/embeddable_host_teams_spec.rb` (FR-041, research R20)
- [X] T117 [P] Document host integration (token minting snippets for Node, PHP, Python; `readerToken`/`getReaderToken`/`onSignInRequested`; `{return_url}`; key rotation) in `docs/developer-guides/docs/` alongside the existing embedding guide, describing mechanisms rather than naming plugins
- [X] T118 Verify the "Feature switched off" edge case end to end: tokens ignored, comment boxes gone, `/embedding/*` and `/embed/conversation/*` return 404, user menu entry hidden, existing comments intact; add missing assertions to `spec/requests/embedding_hosts_controller_spec.rb` and `spec/requests/embed_conversations_controller_spec.rb`
- [X] T119 Privacy sweep: grep all new serializers, views and CSV code under `app/serializers/`, `app/views/embed/`, `app/services/embeddable_host/` for `email`, `ip_address`, `secondary_emails` and confirm only allow-listed fields are emitted (SC-008)
- [ ] T120 Run the automated checks listed in `specs/001-embedded-conversations/quickstart.md` (RSpec, QUnit) and fix failures — **Blocked in the implementation environment** (no Ruby, PostgreSQL, Redis or browser): RSpec and QUnit files were written but not executed. Every changed Ruby file was syntax-checked with the Prism parser.
- [ ] T121 Walk through quickstart.md validation scenarios V1–V15 and the performance spot check (SC-003) in a dev environment — **Blocked in the implementation environment** (no dev server): the walkthrough still has to be done.
- [ ] T122 Run `bin/lint --fix` on all changed files (Ruby, JS/GJS, TS, SCSS, YAML) and `pnpm lint:types` for the updated `Fields` types — **Partly done**: `prettier`, `eslint --fix` and `stylelint` were run on every changed JS/GJS/TS/SCSS file. Ruby lint (`bin/lint` needs Ruby) and `pnpm lint:types` (its content mapper needs a newer Node than the one installed) could not run.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User stories (Phases 3–11)**: All depend on Foundational.
- **Polish (Phase 12)**: Depends on the stories being shipped.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependencies. Hosts get a key in tests via the fabricator (`generate_sso_key!`); the key UI comes in US5.
- **US2 (P1)**: After Foundational. Independent of US1 (visitor path only); T051/T052 edit the same `embed-conversation.js` as US1, so run them after T046 if both are in flight.
- **US3 (P1)**: After Foundational. T057 extends the US1 fragment builder and `comments` actions, so it depends on T044/T045. T053/T055/T056 (visitor teaser) are independent of US1.
- **US4 (P2)**: Depends on US1 (extends `Embed::ResolveReader` and the session flow).
- **US5 (P2)**: After Foundational. Independent of US1–US4.
- **US6 (P2)**: Depends on US5 services (T075, T076) for wiring in T090; T089 itself only needs Foundational.
- **US7 (P3)**: After Foundational. T100/T101 extend the US5 controller, serializer and host page (T079, T080, T083).
- **US8 (P3)**: Depends on US1 (session, fragment, controller).
- **US9 (P3)**: After Foundational. T114/T115 extend the US5 controller and host page.

### Within Each User Story

- Tests are written first and fail before implementation.
- Models/lib → services → controllers/serializers → views/front end.
- Tasks editing the same file (`embed_conversations_controller.rb`, `embed-conversation.js`, `embedding_hosts_controller.rb`, `embedding/host.gjs`) are sequential across stories.

### Parallel Opportunities

- Setup: T002–T005 in parallel after T001.
- Foundational: migrations T007–T010 in parallel; T012, T013, T015–T022 in parallel; T029–T035 in parallel.
- US5 services T075–T077 and front-end pieces T082–T085 in parallel.
- After Foundational, US1, US2 (server parts), US5 and the lib parts of US7 (T095, T096) can proceed in parallel by different developers.

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Service spec spec/services/embed/resolve_reader_spec.rb"
Task: "Service spec spec/services/embed/create_comment_spec.rb"
Task: "Request spec spec/requests/embed_conversations_controller_spec.rb (session + comments create)"
Task: "Job spec spec/jobs/import_embed_reader_avatar_spec.rb"

# Then the avatar job alongside the cache-header change:
Task: "Create app/jobs/regular/import_embed_reader_avatar.rb"
Task: "EmbedController#comments cache headers in app/controllers/embed_controller.rb"
```

## Parallel Example: User Story 5

```bash
Task: "Create app/services/embeddable_host/update_admin_fields.rb"
Task: "Create app/services/embeddable_host/update_settings.rb"
Task: "Create app/services/embeddable_host/rotate_key.rb"
Task: "Extend frontend/discourse/admin/components/admin-embedding-host-form.gjs"
Task: "Create frontend/discourse/app/components/embedding-host/settings-form.gjs"
Task: "Create frontend/discourse/app/components/embedding-host/key-panel.gjs"
```

## Parallel Example: User Story 7

```bash
Task: "Add with_scoped_internal_hosts in lib/final_destination/ssrf_detector.rb"
Task: "Create lib/embed/feed_parser.rb"
Task: "Create app/jobs/regular/poll_embeddable_host_feed.rb and app/jobs/scheduled/poll_embeddable_host_feeds.rb"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 Setup → Phase 2 Foundational.
2. Phase 3 (US1): token → session → comment.
3. **Stop and validate**: quickstart V1–V4 and the FR-001 regression guard (T035).

### Incremental Delivery

1. MVP (US1) → add US2 (visitor sign-in) → add US3 (members-only). This completes all P1 stories and is the beta candidate.
2. Add US5 (host team self-service), then US4 (one identity) and US6 (team moderation).
3. Add US7 (feed), US8 (edit/delete), US9 (reporting).
4. Polish: problem check at GA (T116), docs, lint.

### Parallel Team Strategy

1. Team finishes Setup + Foundational together.
2. Then: Developer A takes US1 → US4 → US8 (iframe/reader path). Developer B takes US5 → US6 → US9 (host team path). Developer C takes US2/US3 visitor parts, then US7.

---

## Notes

- [P] tasks touch different files and have no dependency on unfinished tasks.
- [Story] labels map tasks to spec.md user stories.
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own.
- Never log or re-serialize key material; never emit reader emails or IPs to team-facing surfaces.

---

## Implementation Notes

Decisions made during `/speckit-implement` without a stakeholder:

- Staff log action names (T003) live in `config/locales/client.en.yml` next to the existing `staff_action_logs.actions`, which is where the admin UI reads them from.
- The `private, no-store` cache header for signed-in cookie viewers of `/embed/comments` (T047) is not gated by the feature setting. It only ever makes caching stricter (research R6).
- The `embeddable_host_teams` problem check (T116) only fires while `embed_conversations_enabled` is on.
- New reader sessions are refused while commenting is off. A session issued before commenting was switched off stays valid, so `POST /embed/conversation/comments` answers `403` (US1 #6) rather than `401`.
- An unknown topic answers `404`; a topic that belongs to another host answers `403`.
- `POST /embed/conversation/link_request/email` always answers `204` so that it cannot be used to probe accounts.
- The `embed_reader_link` email is a critical email type, so it is sent even when the account has disabled emails.
- Key ids are 32 hex characters; the plaintext key is 32 random bytes encoded with URL-safe Base64.
- Feed errors are stored as codes (`timeout`, `too_large`, `refused_address`, `http_error`, `unsupported_format`, `parse_error`) and translated when they are serialized.
- The iframe script marks its mount point with `data-configured="true"` once the host page has sent its configuration. System specs use this to wait for the configuration.
- The host-integration guide (T117) is `docs/developer-guides/docs/06-general-guides/06-embedded-conversations.md`. Its token-minting snippets only use each language's standard library.
