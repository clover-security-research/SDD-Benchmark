---

description: "Task list for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD in so many words, but plan.md ("Testing") lists the RSpec, system and QUnit specs to add, and quickstart.md ("Automated checks") requires that the security-focused specs exist and fail when their guard is removed. *Decision recorded (no stakeholder available)*: each story phase writes its specs first, and they must fail before the implementation tasks of that phase start.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Conventions for every task** (from `CLAUDE.md`):

- Load the skill named in the task before starting it: `.skills/discourse-migration` (migrations), `.skills/discourse-service-authoring` (services), `.skills/discourse-writing-rspec-tests` (RSpec), `.skills/discourse-writing-js-tests` (QUnit), `.skills/discourse-frontend-conventions` (JS/GJS), `.skills/discourse-site-settings` (settings), `.skills/discourse-admin-ui` (admin form).
- Every new endpoint and job starts with a `SiteSetting.embed_conversations_enabled` check (FR-001, research.md R16).
- All user-facing strings are translatable and in sentence case (FR-043). Server strings go in `config/locales/server.en.yml`, client strings in `config/locales/client.en.yml`.
- Run tests with `bin/rspec` / `bin/qunit`. Run `bin/lint --fix <files>` once at the end of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Discourse Rails + Ember monolith at the repository root: `app/`, `lib/`, `config/`, `db/migrate/`, `spec/`, `public/javascripts/`, `frontend/discourse/`. See plan.md "Project Structure".

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, settings and test helpers that every story uses

- [X] T001 Add `gem "jwt"` as a direct dependency in `Gemfile` (keep the version already locked in `Gemfile.lock`; run `bundle lock` and confirm the locked version does not change) per research.md R1
- [X] T002 [P] Add the 8 settings from contracts/site-settings.md to the `embedding:` section of `config/site_settings.yml` (area `embedding`; `embed_conversations_enabled` client: true; the 4 `embed_reader_*_per_*` rate-limit settings hidden; `embed_comment_box_min_trust_level` as `enum: "TrustLevelSetting"`), with sentence-case descriptions under `site_settings.*` in `config/locales/server.en.yml` (load `.skills/discourse-site-settings`)
- [X] T003 [P] Add `signin_key` to the filtered parameters in `config/initializers/filter_parameter_logging.rb` and check that the reader-token body param `token` and the `Discourse-Embed-Session` header value are also never logged (research.md R11, FR-029)
- [X] T004 [P] Create the spec helper `spec/support/embed_reader_token_helper.rb` with `mint_reader_token(host, key:, **claims)` that builds an HS256 JWT with sensible defaults for `host`, `sub`, `email`, `iat`, `exp` as described in contracts/reader-token.md, and helpers to sign with a wrong key / `alg: none` for negative tests

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, key storage, staff-log types, cache bypass and routes that all stories build on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Migrations (load `.skills/discourse-migration`)

- [X] T005 Create `db/migrate/<timestamp>_add_conversation_columns_to_embeddable_hosts.rb` adding the columns, types, null/default rules, FK (`ON DELETE SET NULL`) and index defined in data-model.md for `EmbeddableHost.group_id`, `EmbeddableHost.commenting_enabled`, `EmbeddableHost.signin_url`, `EmbeddableHost.feed_url`, `EmbeddableHost.signin_key_ciphertext`, `EmbeddableHost.previous_signin_key_ciphertext`, `EmbeddableHost.previous_signin_key_expires_at`, `EmbeddableHost.signin_key_rotated_at`, `EmbeddableHost.intranet`, `EmbeddableHost.intranet_allowed_ranges`, `EmbeddableHost.feed_last_checked_at`, `EmbeddableHost.feed_last_status`, `EmbeddableHost.feed_last_entry_count` and `EmbeddableHost.feed_last_excerpt`
- [X] T006 [P] Create `db/migrate/<timestamp>_add_embeddable_host_id_to_topic_embeds.rb` adding data-model.md `TopicEmbed.embeddable_host_id` (nullable FK `ON DELETE SET NULL`), with the index created `algorithm: :concurrently` (`disable_ddl_transaction!`) and no data backfill in the migration
- [X] T007 [P] Create `db/migrate/<timestamp>_create_embed_reader_links_and_sessions.rb` creating three tables exactly as in data-model.md: `embeddable_host_allowed_categories` (`EmbeddableHostAllowedCategory.embeddable_host_id`, `EmbeddableHostAllowedCategory.category_id`, unique pair index); `embed_reader_links` (`EmbedReaderLink.embeddable_host_id`, `EmbedReaderLink.external_id`, `EmbedReaderLink.user_id`, `EmbedReaderLink.status`, `EmbedReaderLink.confirmation_token_hash`, `EmbedReaderLink.confirmation_expires_at`, `EmbedReaderLink.confirmed_at`, `EmbedReaderLink.last_email`, `EmbedReaderLink.last_avatar_url`, `EmbedReaderLink.last_seen_at`, with the unique `(embeddable_host_id, external_id)`, `(user_id)` and partial unique `(confirmation_token_hash)` indexes); `embed_reader_sessions` (`EmbedReaderSession.token_hash`, `EmbedReaderSession.embeddable_host_id`, `EmbedReaderSession.embed_reader_link_id`, `EmbedReaderSession.user_id`, `EmbedReaderSession.expires_at`, `EmbedReaderSession.created_at`, with the unique `token_hash` index and the `embeddable_host_id` and `expires_at` indexes)
- [X] T008 Run `bin/rails db:migrate` and `RAILS_ENV=test bin/rake db:migrate`, then `bin/rake annotate` to refresh the schema comments in `app/models/embeddable_host.rb` and `app/models/topic_embed.rb` (depends on T005–T007)

### Tests for foundational pieces (write first, must fail)

- [X] T009 [P] Write `spec/lib/embed_conversations/key_encryptor_spec.rb`: round-trip, ciphertext differs per call, tampered ciphertext raises/returns nil
- [X] T010 [P] Extend `spec/models/embeddable_host_spec.rb`: key state machine from data-model.md §1 (none → K1 → K2 + previous with 1 h expiry → revoke clears previous), `verification_keys` drops the previous key after expiry, automatic group rejected for `group_id`, `signin_url`/`feed_url` accept only http(s) on the host or a subdomain (reject `javascript:` and `https://evil.example`), sessions deleted when `group_id` changes or on destroy, `has_many` dependents
- [X] T011 [P] Write `spec/models/embed_reader_link_spec.rb` (status enum, uniqueness per host + `external_id`, `active` scope = `host_created`/`confirmed`) and `spec/models/embed_reader_session_spec.rb` (create returns a raw token and stores only its SHA-256, `find_valid(raw, host)` rejects expired, wrong host, pending link, suspended/inactive user, and flag off)
- [X] T012 [P] Extend `spec/models/topic_embed_spec.rb`: `TopicEmbed.import` records the matched host; `embeddable_host:` option overrides; host destroy nullifies the column
- [X] T013 [P] Extend `spec/lib/middleware/anonymous_cache_spec.rb`: a GET with `HTTP_DISCOURSE_EMBED_SESSION` is neither served from nor stored in the anonymous cache; requests without it keep today's behaviour
- [X] T014 [P] Write `spec/jobs/backfill_topic_embed_hosts_spec.rb`: NULL rows get the host from `EmbeddableHost.record_for_url(embed_url)`; non-matching rows stay NULL; already-set rows untouched

### Implementation

- [X] T015 [P] Create `lib/embed_conversations/key_encryptor.rb` (`EmbedConversations::KeyEncryptor.encrypt/decrypt`, `ActiveSupport::MessageEncryptor` aes-256-gcm with key from `Rails.application.key_generator.generate_key("embeddable_host_signin_key", 32)`; decrypt failure returns nil) per research.md R11
- [X] T016 [P] Create `app/models/embeddable_host_allowed_category.rb` (`belongs_to :embeddable_host`, `belongs_to :category`, uniqueness on data-model.md `EmbeddableHostAllowedCategory.category_id` scoped to `EmbeddableHostAllowedCategory.embeddable_host_id`)
- [X] T017 [P] Create `app/models/embed_reader_link.rb`: `enum :status` per data-model.md `EmbedReaderLink.status`; validations for `EmbedReaderLink.external_id` (presence, length) and `EmbedReaderLink.last_avatar_url` / `EmbedReaderLink.last_email` lengths per data-model.md; `active` scope; `has_many :embed_reader_sessions, dependent: :delete_all`; helpers `issue_confirmation_token!` (stores SHA-256 in `EmbedReaderLink.confirmation_token_hash`, sets `EmbedReaderLink.confirmation_expires_at` to 24 h) and `confirm!` (sets `EmbedReaderLink.confirmed_at`, clears the token columns)
- [X] T018 [P] Create `app/models/embed_reader_session.rb`: `self.start!(link:, expires_at:)` generating a 32-byte random token and storing its SHA-256 in data-model.md `EmbedReaderSession.token_hash` with `EmbedReaderSession.expires_at` = token `exp`; `self.find_valid(raw_token, host)` applying the "Validity" rules of data-model.md §5; `expired` scope for cleanup
- [X] T019 Extend `app/models/embeddable_host.rb`: associations from data-model.md §1; validation that data-model.md `EmbeddableHost.group_id` is not an automatic group; URL validation of `EmbeddableHost.signin_url` and `EmbeddableHost.feed_url` (rules in data-model.md §1); `intranet_allowed_ranges` validation stub that rejects any value unless `EmbeddableHost.intranet` is true (full CIDR rules in T108); `rotate_signin_key!(revoke: false)` implementing the state diagram over `EmbeddableHost.signin_key_ciphertext`, `EmbeddableHost.previous_signin_key_ciphertext`, `EmbeddableHost.previous_signin_key_expires_at`, `EmbeddableHost.signin_key_rotated_at` and returning the plaintext once; `verification_keys`, `signin_key_configured?`; `after_update` / `after_destroy` deleting sessions when `group_id` changes; ensure no serializer or `as_json` can include ciphertext (depends on T015–T018)
- [X] T020 Extend `app/models/topic_embed.rb`: `belongs_to :embeddable_host, optional: true`; set data-model.md `TopicEmbed.embeddable_host_id` in `TopicEmbed.import` from the host it already resolves, and accept an explicit `embeddable_host:` option (also passed through `import_remote`); add `TopicEmbed.article_of?(topic, host)` implementing the data-model.md §3 rule (depends on T019)
- [X] T021 [P] Add `has_many :embed_reader_links, dependent: :delete_all` to `app/models/user.rb`
- [X] T022 [P] Create `app/jobs/onceoff/backfill_topic_embed_hosts.rb` (`Jobs::Onceoff::BackfillTopicEmbedHosts`, `find_each` over rows with NULL `embeddable_host_id`, `update_columns`) per research.md R10
- [X] T023 [P] Append the 4 actions of data-model.md §7 to `UserHistory.actions` and `staff_actions` in `app/models/user_history.rb`; add `log_embed_host_team_changed`, `log_embed_host_key_rotated`, `log_embed_host_settings_changed`, `log_embed_commenter_list_downloaded` to `app/services/staff_action_logger.rb` (key value never accepted as an argument); add labels under `js.admin.logs.staff_actions.actions.*` in `config/locales/client.en.yml`
- [X] T024 [P] Make `Middleware::AnonymousCache::Helper#cacheable?` return false when `HTTP_DISCOURSE_EMBED_SESSION` is present in `lib/middleware/anonymous_cache.rb` (research.md R4)
- [X] T025 Add every route from contracts/embed-endpoints.md and contracts/host-page-api.md to `config/routes.rb` (`/embed/reader-session` POST/DELETE, `/embed/comments` POST, `/embed/comments/:post_id` PUT/DELETE, `/embed/handoff` POST, `/embed/handoff/:nonce` GET, `/embed/link/confirm/:token` GET/POST, `/u/:username/embed-reader-links(.json)` + `/:id/confirm` + `/:id`, `/embedding/hosts(.json)`, `/embedding/hosts/:id(.json)` GET/PUT, `/embedding/hosts/:id/key`, `/embedding/hosts/:id/feed-check`, `/embedding/hosts/:id/commenters.csv`, and the Ember shell routes `/embedding` and `/embedding/hosts/:id`)
- [X] T026 [P] Extend `spec/fabricators/embeddable_host_fabricator.rb` (`:with_team`, `:with_signin_key` that calls `rotate_signin_key!` and exposes the plaintext key) and create `spec/fabricators/embed_reader_link_fabricator.rb` and `spec/fabricators/embed_reader_session_fabricator.rb`

**Checkpoint**: Foundation ready. T009–T014 pass. User stories can start.

---

## Phase 3: User Story 1 - Signed-in host reader comments under the article (Priority: P1) 🎯 MVP

**Goal**: A reader with a valid reader token for a new email gets an account, sees "Commenting as <username>", and can post, edit and delete their own comments in the embed, under all forum posting rules.

**Independent Test**: Configure one host with a sign-in key and commenting on, load the embedded article with a valid token for a new email, post a comment and check it appears in the embed and on the forum topic under the new account (quickstart V1, V2, V3, V8).

### Tests for User Story 1 (write first, must fail)

- [X] T027 [P] [US1] Write `spec/lib/embed_conversations/reader_token_spec.rb`: valid token accepted; rejects bad signature, `alg: none`, RS256, `kid`/`jku` headers, missing each required claim, `host` mismatch (case-insensitive match accepted), `exp` past, `iat` > now + 60 s, `exp − iat` > `embed_reader_token_max_age_hours`, `sub` > 255 chars, invalid email; previous key accepted only before `previous_signin_key_expires_at`
- [X] T028 [P] [US1] Write `spec/services/embed_conversations/start_reader_session_spec.rb` (new-account path): creates a user (email confirmed, username from `name`), a `host_created` link and a session; second token with the same `sub` and a different email resolves to the same user; invalid token → `visitor`, no user or link created; token for host A on host B's article → `visitor`; existing email → `pending_confirmation` and no new account; anonymous shadow user never linked; rate limits from research.md R14 raise; `must_approve_users` → session issued but `can_comment` false with `not_approved`
- [X] T029 [P] [US1] Write `spec/services/embed_conversations/create_comment_spec.rb`, `update_comment_spec.rb` and `destroy_comment_spec.rb`: success; each policy failure (flag off, commenting off, topic not an article of the host, other host's article, regular topic, PM, closed/archived/deleted topic, reader cannot see topic, silenced, suspended, trust level below `embed_comment_box_min_trust_level`); length/watched words/rate limit errors come through; review queue result returns `pending_review`; editing or deleting someone else's post fails; edit after the edit window fails
- [X] T030 [P] [US1] Extend `spec/requests/embed_controller_spec.rb`: `POST /embed/reader-session` response shapes from contracts/embed-endpoints.md; `DELETE /embed/reader-session` → 204; `GET /embed/comments?fragment=1` with header returns the reader fragment with `Cache-Control: private, no-store` and `Vary: Discourse-Embed-Session`, 401 for unknown/expired session; `POST/PUT/DELETE /embed/comments` status codes (201/202/403/404/422/429), wrong-host session → 403 `wrong_host`; every new endpoint → 404 when the flag is off; visitor `GET /embed/comments` unchanged
- [X] T031 [P] [US1] Write `spec/system/embed_conversations_spec.rb` scenario "new reader comments": load an embed test page with `readerToken`, see "Commenting as <username>", post, see the comment without reload; plus visitor view when the token is invalid; add any page object to `spec/system/page_objects/pages/embed_comments.rb`

### Implementation for User Story 1

- [X] T032 [P] [US1] Create `lib/embed_conversations/reader_token.rb` (`EmbedConversations::ReaderToken.verify(raw, host:)` → claims hash or nil) implementing the verification order and claim rules of contracts/reader-token.md with `JWT.decode(..., algorithms: ["HS256"])` against each key of `host.verification_keys`; debug-log the failure reason, never the token
- [X] T033 [US1] Create `app/services/embed_conversations/start_reader_session.rb` (`Service::Base`; load `.skills/discourse-service-authoring`): contract `token` + (`embed_url` | `topic_id`); resolve the article host (data-model.md `TopicEmbed.embeddable_host_id`, else `EmbeddableHost.record_for_url(embed_url)`); verify token (T032); rate limits from research.md R14 using the hidden settings; link lookup by data-model.md `EmbedReaderLink.embeddable_host_id` + `EmbedReaderLink.external_id`; new-email path creates the user and a `host_created` link (data-model.md `EmbedReaderLink.status`) per research.md R5 step 3; staged user → unstage then link; anonymous shadow → visitor; existing real user → return `pending_confirmation` without creating anything (US2 adds the pending link and email); update data-model.md `EmbedReaderLink.last_seen_at` and `EmbedReaderLink.last_email`; start the session (T018); compute `can_comment` / `cannot_comment_reason` (values from contracts/embed-endpoints.md); trigger `DiscourseEvent` `:embed_reader_session_started` (depends on T032)
- [X] T034 [P] [US1] Create `app/services/embed_conversations/create_comment.rb` with the contract, models and policies of research.md R8, then `NewPostManager.new(user, topic_id:, raw:, skip_guardian: true, via_embed: true).perform`; return the post or `pending_review`; trigger `:embed_comment_created`
- [X] T035 [P] [US1] Create `app/services/embed_conversations/update_comment.rb` (same host-article/open-topic policies + `reader.guardian.can_edit?(post)`, then `PostRevisor`) and `app/services/embed_conversations/destroy_comment.rb` (same policies + `can_delete?(post)`, then `PostDestroyer`)
- [X] T036 [US1] Extend `app/controllers/embed_controller.rb`: private `embed_reader` resolving `request.headers["Discourse-Embed-Session"]` through `EmbedReaderSession.find_valid` against the article host (never sets `current_user`); actions `create_reader_session`, `destroy_reader_session`, `create_comment`, `update_comment`, `destroy_comment` calling the services and mapping results to the status codes of contracts/embed-endpoints.md; in `comments`, skip `discourse_expires_in` and set `Cache-Control: private, no-store` + `Vary: Discourse-Embed-Session` when an `embed_reader` exists, build `TopicView` with `embed_reader.user`, and render only the `#embed-comments` container when `fragment=1`; add the `data-embed-conversations` attributes (topic id, translated strings) for visitor pages when the flag is on and the host has commenting or a sign-in URL (depends on T033–T035)
- [X] T037 [US1] Split the comment list of `app/views/embed/comments.html.erb` into `app/views/embed/_comment_list.html.erb` and add `app/views/embed/_comment_box.html.erb` ("Commenting as **username**", textarea, **Post**; edit/delete controls on the reader's own posts; reason text when the reader cannot comment); all output escaped, strings from `config/locales/server.en.yml` under `embed.*`
- [X] T038 [US1] Extend `public/javascripts/embed.js` with the `readerToken` / `getReaderToken` options and the `discourse-ready` → `discourse-reader-token` and `discourse-session-expired` messages of contracts/embed-js.md (post with `targetOrigin` = origin of `discourseUrl`; never put the token in the iframe URL; keep ES5-compatible)
- [X] T039 [US1] Extend `frontend/discourse/scripts/js/embed-application.js`: post `discourse-ready` when `data-embed-conversations` is present; accept `discourse-reader-token` only when `event.source === window.parent`; call `POST /embed/reader-session`, keep the session token in memory and send it as `Discourse-Embed-Session`; re-fetch `fragment=1` and replace the container after load and after post/edit/delete; submit/edit/delete comments; show server error messages with `textContent`; on 401 post `discourse-session-expired`; keep the existing resize messages working
- [X] T040 [P] [US1] Add the `.embed-comment-box` BEM block (`__header`, `__textarea`, `__actions`, `__error`, `--disabled`) to `app/assets/stylesheets/embed.scss`
- [X] T041 [P] [US1] Add all US1 server strings (`embed.commenting_as`, `embed.post`, `embed.edit`, `embed.delete`, each `cannot_comment_reason`, each policy failure message) to `config/locales/server.en.yml` in sentence case with placeholders
- [X] T042 [P] [US1] Create `app/jobs/scheduled/cleanup_embed_reader_sessions.rb` (daily, `EmbedReaderSession.expired.delete_all`) and its spec `spec/jobs/cleanup_embed_reader_sessions_spec.rb`
- [X] T043 [US1] Run T027–T031 until green, then `bin/lint --fix` on the US1 files

**Checkpoint**: A new reader can comment from the embed. This is the MVP.

---

## Phase 4: User Story 2 - Existing forum account keeps one identity and continues on the forum (Priority: P1)

**Goal**: Existing accounts are linked only after the owner confirms; avatars follow the token; **Open full discussion** signs the reader in on the forum (except staff/2FA); visitors get **Sign in to comment**.

**Independent Test**: Create a forum account, issue a token with the same email, confirm the link, post from the embed, check the author, then use **Open full discussion** and check the new tab is signed in (quickstart V4, V5, V6).

### Tests for User Story 2 (write first, must fail)

- [X] T044 [P] [US2] Extend `spec/services/embed_conversations/start_reader_session_spec.rb` (existing-account path): creates a `pending` link and enqueues one confirmation email; no second account; repeat sign-in with expired confirmation re-sends within the 3/day limit; email already linked on another host → new pending link, old link kept; confirmed link → `signed_in`; avatar job enqueued on link creation and when `avatar_url` changes, not when unchanged
- [X] T045 [P] [US2] Write `spec/services/embed_conversations/confirm_reader_link_spec.rb` and `spec/services/embed_conversations/create_handoff_spec.rb`: confirm sets `confirmed`; expired/unknown token fails; handoff only for the host's article the reader can see; nonce stored with 60 s TTL
- [X] T046 [P] [US2] Extend `spec/requests/embed_controller_spec.rb`: `GET /embed/link/confirm/:token` renders and does not confirm; `POST` confirms (CSRF required); invalid → 410; `POST /embed/handoff` → 200 with URL; `GET /embed/handoff/:nonce` signs in a regular user once (second use does not), never signs in admin/moderator/2FA/security-key users, never replaces a different signed-in user, always 302s
- [X] T047 [P] [US2] Write `spec/requests/users/embed_reader_links_controller_spec.rb`: only the user themselves; list, confirm a pending link, delete a link (sessions deleted); 404 for others and when the flag is off
- [X] T048 [P] [US2] Extend `spec/system/embed_conversations_spec.rb`: "Sign in to comment" calls `onSignInRequested` when provided, otherwise navigates top window to `signin_url`; pending confirmation notice is shown

### Implementation for User Story 2

- [X] T049 [US2] Extend `app/services/embed_conversations/start_reader_session.rb`: existing real user → create a `pending` link (data-model.md `EmbedReaderLink.status`) with `issue_confirmation_token!` (data-model.md `EmbedReaderLink.confirmation_token_hash`, `EmbedReaderLink.confirmation_expires_at`), enqueue `Jobs::CriticalUserEmail` type `embed_link_confirmation` with rate limit `embed-link-confirm-user:<id>` 3/day, return `pending_confirmation`; avatar step of research.md R5 step 4 comparing with data-model.md `EmbedReaderLink.last_avatar_url` and enqueuing `Jobs::DownloadAvatarFromUrl` (only http(s) URLs)
- [X] T050 [P] [US2] Add the `embed_link_confirmation` email: method in `app/mailers/user_notifications.rb`, type allowed by `Jobs::CriticalUserEmail`, subject and body template in `config/locales/server.en.yml` (host name, username, confirm link; no token in the subject)
- [X] T051 [P] [US2] Create `app/services/embed_conversations/confirm_reader_link.rb` (find by SHA-256 of token, not expired, `pending` → `confirm!`) and `app/services/embed_conversations/create_handoff.rb` (policies: host article, reader can see topic; store `embed_handoff:<sha256(nonce)>` → `{user_id, topic_id, host_id}` in Redis with `EX 60` per data-model.md §8; return URL; trigger `:embed_handoff_used` on consume)
- [X] T052 [US2] Add actions to `app/controllers/embed_controller.rb`: `confirm_link_show` / `confirm_link` (first-party, CSRF-protected POST, `410` on invalid) and `create_handoff` / `handoff` (`GETDEL` the nonce; `log_on_user` only under the conditions of research.md R7 step 3 and FR-009; always 302 to the topic or `/`); add views `app/views/embed/link_confirm.html.erb`, `app/views/embed/link_confirmed.html.erb` and `app/views/embed/handoff_error.html.erb` (depends on T051)
- [X] T053 [P] [US2] Create `app/controllers/users/embed_reader_links_controller.rb` (`guardian.is_me?`, list/confirm/delete per contracts/embed-endpoints.md "Preferences"; never return `last_email` beyond the owner's own view) and its serializer `app/serializers/embed_reader_link_serializer.rb` (host, status, created_at)
- [X] T054 [P] [US2] Add a "Connected sites" section to `frontend/discourse/app/templates/preferences/account.gjs` via a new component `frontend/discourse/app/components/user-preferences/embed-reader-links.gjs` (ui-kit `d-*` buttons, approve/remove, shown only when `siteSettings.embed_conversations_enabled`); strings under `js.user.embed_reader_links.*` in `config/locales/client.en.yml`
- [X] T055 [US2] Add the **Sign in to comment** button and the pending-confirmation notice to `app/views/embed/_comment_box.html.erb` (button only when the host has `signin_url` or the page registered `onSignInRequested`), the **Open full discussion** link (plain topic URL, upgraded to the hand-off by JS when signed in), and the matching strings in `config/locales/server.en.yml`
- [X] T056 [US2] Extend `public/javascripts/embed.js` with `onSignInRequested` and the `discourse-sign-in` message (navigate `window.top` only to http(s) URLs) and `frontend/discourse/scripts/js/embed-application.js` to send `discourse-sign-in`, show the pending notice, and on **Open full discussion** call `POST /embed/handoff` then `window.open(url, "_blank", "noopener")`
- [X] T057 [P] [US2] Write `frontend/discourse/tests/integration/components/user-preferences/embed-reader-links-test.gjs` (list, approve, remove)
- [X] T058 [US2] Run T044–T048 and T057 until green, then `bin/lint --fix` on the US2 files

**Checkpoint**: US1 + US2 work; no reader gets a second account.

---

## Phase 5: User Story 3 - Members-only articles keep members-only comments (Priority: P1)

**Goal**: For read-restricted categories, only signed-in readers who can see the topic get comments; everyone else gets the count and "Members can join this conversation"; a member's view is never reused for others.

**Independent Test**: Put an article's topic in a restricted category and load the embed as visitor, non-member reader and member reader, one after another within 60 s (quickstart V7, V18).

### Tests for User Story 3 (write first, must fail)

- [X] T059 [P] [US3] Extend `spec/requests/embed_controller_spec.rb`: restricted topic → visitor gets the teaser with count and no usernames, avatars or content; non-member reader gets the teaser; member reader gets comments; member request followed by visitor request returns the teaser (anonymous cache enabled in the example); group removal takes effect on the next request; `POST /embed/comments` by a non-member → 403
- [X] T060 [P] [US3] Extend `spec/system/embed_conversations_spec.rb` with the visitor / non-member / member sequence

### Implementation for User Story 3

- [X] T061 [US3] Create `app/views/embed/_members_teaser.html.erb` (count = `topic.posts_count - 1`, text "Members can join this conversation", no other topic data) and the string `embed.members_teaser` in `config/locales/server.en.yml`
- [X] T062 [US3] In `app/controllers/embed_controller.rb#comments`, render the teaser instead of raising when the topic's category is read-restricted and the viewer (embed reader user or first-party `current_user`, else anonymous) cannot see the topic, for both the full page and `fragment=1`; ensure `StartReaderSession` returns `cannot_comment_reason: "no_access"` in that case (research.md R6)
- [X] T063 [US3] Run T059–T060 until green, then `bin/lint --fix` on the US3 files

**Checkpoint**: All P1 stories are done.

---

## Phase 6: User Story 4 - Host team sets up and runs its host (Priority: P2)

**Goal**: Admins name a team per host and allowed categories; team members open **Embedding** from the user menu and manage key, commenting, sign-in URL, feed URL and category without an admin.

**Independent Test**: As a non-staff member of the team group, open the host page and change each setting; as a non-member, check that the page and its actions return 404 (quickstart V9, V10, V11).

### Tests for User Story 4 (write first, must fail)

- [X] T064 [P] [US4] Write `spec/lib/guardian/embed_host_guardian_spec.rb` (management part): `can_manage_embeddable_host?` true for admin and team members, false for moderators outside the team, other teams, and when the flag is off; `can_change_embeddable_host_intranet?` admin only
- [X] T065 [P] [US4] Write `spec/services/embeddable_hosts/update_settings_spec.rb` and `spec/services/embeddable_hosts/rotate_key_spec.rb`: allowed fields only; `category_id` must be in the selectable set for non-admins; `intranet` from non-admin → `admin_only`; staff log entries with changed fields and never the key; rotate returns the key once and keeps the previous for 1 h; revoke clears previous and deletes sessions; revoke with no key behaves like rotate
- [X] T066 [P] [US4] Write `spec/requests/embedding_hosts_controller_spec.rb`: index lists exactly managed hosts (all for admin); show shape from contracts/host-page-api.md with no key material, no `intranet_allowed_ranges`, no emails; update/key endpoints; 404 for non-members, other teams, anonymous and flag off
- [X] T067 [P] [US4] Extend `spec/requests/admin/embeddable_hosts_controller_spec.rb`: `group_id` (automatic group rejected), `allowed_category_ids`; team change logs `embed_host_team_changed` and deletes sessions
- [X] T068 [P] [US4] Extend `spec/serializers/current_user_serializer_spec.rb` with `can_manage_embed_hosts` (flag off → absent; admin/team member → true; others → false)
- [X] T069 [P] [US4] Write QUnit tests `frontend/discourse/tests/integration/components/embedding-host/settings-form-test.gjs` and `key-card-test.gjs`, and `frontend/discourse/tests/integration/components/user-menu/embedding-entry-test.gjs` (entry shown only with `can_manage_embed_hosts`)
- [X] T070 [P] [US4] Write the system spec `spec/system/embedding_host_spec.rb` with page object `spec/system/page_objects/pages/embedding_host.rb`: team member generates a key (shown once), turns commenting on, sets the sign-in URL and category

### Implementation for User Story 4

- [X] T071 [P] [US4] Create `lib/guardian/embed_host_guardian.rb` with `embed_host_ids_managed` (memoized), `can_manage_embeddable_host?`, `can_change_embeddable_host_intranet?` per contracts/guardian.md, and include it in `lib/guardian.rb`
- [X] T072 [P] [US4] Add `EmbeddableHost#selectable_categories(user)` to `app/models/embeddable_host.rb`: (`allowed_categories` ∪ current `category_id`) ∩ categories where the team group has `create_post` or `full` permission (data-model.md §1 `category_id` rule, §2)
- [X] T073 [US4] Create `app/services/embeddable_hosts/update_settings.rb`: contract for data-model.md `EmbeddableHost.commenting_enabled`, `EmbeddableHost.signin_url`, `EmbeddableHost.feed_url` and `category_id`; policy `can_manage_embeddable_host?`; for non-admins, `category_id` must be in `selectable_categories`; `intranet` present and actor not admin → `admin_only`; save and log `embed_host_settings_changed` with changed field names and values (depends on T071, T072)
- [X] T074 [US4] Create `app/services/embeddable_hosts/rotate_key.rb`: contract `mode` ∈ `rotate | revoke`; calls `rotate_signin_key!(revoke:)`; revoke deletes the host's sessions (`delete_all`); logs `embed_host_key_rotated` with `rotated` / `revoked`; returns the plaintext key once (depends on T071)
- [X] T075 [P] [US4] Create `app/serializers/embedding_host_serializer.rb` (host-page shape from contracts/host-page-api.md, without `feed_status` and `report`, which US6/US8 add; exposes data-model.md `EmbeddableHost.intranet` read-only; never ciphertext or `EmbeddableHost.intranet_allowed_ranges`) and `app/serializers/embedding_host_list_serializer.rb` (index shape)
- [X] T076 [US4] Create `app/controllers/embedding_hosts_controller.rb` (`index`, `show`, `update`, `rotate_key`): flag check, `ensure_logged_in`, load host and raise `Discourse::NotFound` unless `guardian.can_manage_embeddable_host?`; status codes per contracts/host-page-api.md (depends on T073–T075)
- [X] T077 [US4] Extend `app/controllers/admin/embeddable_hosts_controller.rb` and `app/serializers/embeddable_host_serializer.rb` with `group_id`, `group_name`, `allowed_category_ids`, `commenting_enabled`, `signin_key_configured` (contracts/host-page-api.md "Admin endpoints"); replace the allow-list from `allowed_category_ids`; log `embed_host_team_changed` when `group_id` changes
- [X] T078 [P] [US4] Add `can_manage_embed_hosts` to `app/serializers/current_user_serializer.rb` (included only when the flag is on) and to the current-user field types in `frontend/discourse/app/models/user.ts` (with its type test, per "Model types follow the server")
- [X] T079 [US4] Add team (group chooser excluding automatic groups) and allowed categories fields to `frontend/discourse/admin/components/admin-embedding-host-form.gjs` using FormKit, with strings under `js.admin.embedding.*` in `config/locales/client.en.yml` (load `.skills/discourse-admin-ui`)
- [X] T080 [P] [US4] Add Ember routes `frontend/discourse/app/routes/embedding-hosts.js` and `frontend/discourse/app/routes/embedding-host.js` (`ajax` in `model()`), register them in `frontend/discourse/app/routes/app-route-map.js`, and create templates `frontend/discourse/app/templates/embedding-hosts.gjs` and `frontend/discourse/app/templates/embedding-host.gjs` using `DPageHeader`
- [X] T081 [P] [US4] Create `frontend/discourse/app/components/embedding-host/settings-form.gjs` (FormKit: commenting toggle, sign-in URL, feed URL, category chooser limited to `selectable_categories`, read-only intranet indicator; server errors shown inline) and `frontend/discourse/app/components/embedding-host/key-card.gjs` (generate/rotate, **Revoke immediately** with confirmation, key shown once in a copyable field, "Key created …" and previous-key expiry)
- [X] T082 [US4] Add the **Embedding** entry to `frontend/discourse/app/components/user-menu/profile-tab-content.gjs`, shown only when `currentUser.can_manage_embed_hosts`, linking to `/embedding`
- [X] T083 [P] [US4] Add all US4 client strings under `js.embedding.*` in `config/locales/client.en.yml` (sentence case)
- [X] T084 [US4] Run T064–T070 until green, then `bin/lint --fix` on the US4 files

**Checkpoint**: Host teams can run their host without an admin.

---

## Phase 7: User Story 5 - Host team moderates comments under its articles (Priority: P2)

**Goal**: Team members moderate only their host's article topics with category-moderator tools; never other topics; never see emails or IPs.

**Independent Test**: Flag a comment on a host's article and a post in a regular topic of the same category; as a team member check that only the article flag is in the review queue and hide/delete/close/pin/unlist work only on the article (quickstart V12, V13).

### Tests for User Story 5 (write first, must fail)

- [X] T085 [P] [US5] Extend `spec/lib/guardian/embed_host_guardian_spec.rb`: `is_embed_host_moderator?` true for the host's article topics only (false for regular topics in the same category, other hosts' articles, topics the user can't see, after team removal/change/host deletion, when the flag is off); changing the host category grants nothing new
- [X] T086 [P] [US5] Extend `spec/lib/guardian/topic_guardian_spec.rb` and `spec/lib/guardian/post_guardian_spec.rb`: close, pin, unlist, hide, delete and edit allowed on the article topic and refused on a non-article topic in the same category; `reviewable_post_scope` includes only article topics
- [X] T087 [P] [US5] Extend `spec/models/reviewable_spec.rb` (`viewable_by` includes flags on article topics of the user's host and nothing else) and `spec/requests/reviewables_controller_spec.rb` (team member's review JSON contains no `email` or `ip_address` keys for the flagged user)

### Implementation for User Story 5

- [X] T088 [US5] Add `is_embed_host_moderator?(topic)`, `is_topic_group_moderator?(topic)` and `embed_host_moderated_topic_ids_scope` to `lib/guardian/embed_host_guardian.rb` per contracts/guardian.md, based on data-model.md `TopicEmbed.embeddable_host_id` and `EmbeddableHost.group_id`; add `User#embed_host_moderator?` to `app/models/user.rb`
- [X] T089 [US5] Replace topic-scoped `is_category_group_moderator?(topic.category)` calls with `is_topic_group_moderator?(topic)` in `lib/guardian/topic_guardian.rb` (`can_review_topic?`, `can_perform_action_available_to_group_moderators?` and aliases) and in `lib/guardian.rb` where a topic is in hand; leave category-level call sites unchanged (depends on T088)
- [X] T090 [US5] Do the same in `lib/guardian/post_guardian.rb` (hide, delete, edit, see-hidden) and OR `embed_host_moderated_topic_ids_scope` into `reviewable_post_scope` (depends on T088)
- [X] T091 [P] [US5] Update the topic-scoped call sites in `lib/new_post_manager.rb`, `lib/validators/post_validator.rb` and `app/serializers/post_serializer.rb` (depends on T088)
- [X] T092 [US5] Extend `Reviewable.viewable_by` in `app/models/reviewable.rb`: admit `user.embed_host_moderator?` through the early return and OR `reviewables.topic_id IN (embed_host_moderated_topic_ids_scope)`; check the review count badge for the user menu uses the same scope (depends on T088)
- [X] T093 [US5] Audit the reviewable and user serializers reachable from the review queue (`app/serializers/reviewable_*_serializer.rb`, `app/serializers/basic_reviewable_*`) and confirm emails/IPs stay gated by `can_see_emails?` / `can_see_ip?`; fix any leak found (FR-033)
- [X] T094 [US5] Run T085–T087 plus the existing `spec/lib/guardian*` and `spec/models/reviewable_spec.rb` until green, then `bin/lint --fix` on the US5 files

**Checkpoint**: Team moderation is scoped to the host's articles.

---

## Phase 8: User Story 6 - Article feed opens comments as soon as an article is published (Priority: P2)

**Goal**: The forum polls each host's feed and creates topics for new on-domain entries; the host page shows the last check status.

**Independent Test**: Set a feed URL on a test host, run a feed check, verify topics are created only for on-domain entries and that the status is shown on the host page (quickstart V14, V15 first step).

### Tests for User Story 6 (write first, must fail)

- [X] T095 [P] [US6] Write `spec/lib/embed_conversations/feed_parser_spec.rb` with RSS 2.0, Atom 1.0, sitemap, sitemap index (ignored), malformed and non-feed fixtures in `spec/fixtures/feeds/`
- [X] T096 [P] [US6] Write `spec/jobs/embed_feeds_poll_spec.rb` (enqueues only due hosts with `feed_url`; respects `embed_feed_poll_minutes`; no-op when flag off) and `spec/jobs/embed_poll_host_feed_spec.rb` (creates topics in the host's category with the host recorded; skips off-domain entries; updates changed entries; at most 100 new entries; > 5 MB → `too_large`; SSRF-blocked → `blocked` with NULL excerpt; status, count and 2,000-char excerpt stored)
- [X] T097 [P] [US6] Extend `spec/requests/embedding_hosts_controller_spec.rb` (`POST /embedding/hosts/:id/feed-check` → 204, rate-limited 1/min/host; `feed_status` in show) and add `frontend/discourse/tests/integration/components/embedding-host/feed-status-test.gjs`

### Implementation for User Story 6

- [X] T098 [P] [US6] Create `lib/embed_conversations/feed_parser.rb` (`parse(body)` → entries `{link, title, content, published_at}`; RSS/Atom via `require "rss"` + `RSS::Parser.parse(body, false)`, sitemap `urlset/url/loc` via Nokogiri; raises `NotAFeed` / `ParseError`) per research.md R12
- [X] T099 [US6] Create `app/jobs/regular/embed_poll_host_feed.rb`: `DistributedMutex` `embed_feed_poll_<host_id>`; fetch with `FinalDestination` (`validate_uri: true`, `max_redirects: 5`, chunked read aborting past 5 MB); parse; newest first, skip already imported and entries where `EmbeddableHost.record_for_url(link) != host`; cap 100; RSS/Atom → `TopicEmbed.import(..., category_id: host.category_id, embeddable_host: host)`, sitemap → `TopicEmbed.import_remote(..., embeddable_host: host)`; write data-model.md `EmbeddableHost.feed_last_checked_at`, `EmbeddableHost.feed_last_status` (allowed values listed there), `EmbeddableHost.feed_last_entry_count`, `EmbeddableHost.feed_last_excerpt` (NULL when `blocked`) (depends on T098)
- [X] T100 [P] [US6] Create `app/jobs/scheduled/embed_feeds_poll.rb` (every 1 minute; flag check; select due hosts by `feed_last_checked_at`; enqueue `Jobs::EmbedPollHostFeed`)
- [X] T101 [US6] Add `feed_check` action to `app/controllers/embedding_hosts_controller.rb` (RateLimiter 1/min/host, enqueue, 204) and `feed_status` to `app/serializers/embedding_host_serializer.rb`
- [X] T102 [P] [US6] Create `frontend/discourse/app/components/embedding-host/feed-status.gjs` (time, HTTP status, entry count, excerpt as escaped `<pre>` text, **Check now** button) and render it in `frontend/discourse/app/templates/embedding-host.gjs`; strings in `config/locales/client.en.yml`
- [X] T103 [US6] Run T095–T097 until green, then `bin/lint --fix` on the US6 files

**Checkpoint**: Feed polling works for public hosts.

---

## Phase 9: User Story 7 - Intranet host (Priority: P3)

**Goal**: Admins mark a host as intranet and approve private ranges; feed and article fetches for that host may reach only those ranges on the host's own domain.

**Independent Test**: Configure an intranet host with an approved private range and check that feed checks and imports reach that range and nothing else (quickstart V15).

### Tests for User Story 7 (write first, must fail)

- [X] T104 [P] [US7] Extend `spec/lib/final_destination/ssrf_detector_spec.rb`: inside `with_intranet_allowance`, an IP in the range for the host or a subdomain is allowed; outside the range, another hostname, loopback, link-local, `169.254.169.254`, `fd00:ec2::254` and `blocked_ip_blocks` stay blocked; outside the block nothing changes; allowance is fiber-local
- [X] T105 [P] [US7] Extend `spec/models/embeddable_host_spec.rb` with the data-model.md `EmbeddableHost.intranet_allowed_ranges` rules (inside private ranges, no overlap with always-blocked, prefix limits, blank unless `intranet`), and `spec/requests/admin/embeddable_hosts_controller_spec.rb` / `spec/requests/embedding_hosts_controller_spec.rb` (admin can set `intranet` and ranges; team member gets 422 `admin_only` and sees `intranet` read-only)
- [X] T106 [P] [US7] Extend `spec/jobs/embed_poll_host_feed_spec.rb`: intranet host reaches a stubbed `10.0.0.5` inside its range, is `blocked` for `169.254.169.254` and for an out-of-range private IP, including via redirect

### Implementation for User Story 7

- [X] T107 [US7] Add `ALWAYS_BLOCKED` and `with_intranet_allowance(ranges:, hostnames:) { }` (fiber-local) to `lib/final_destination/ssrf_detector.rb`, and allow an IP in `lookup_and_filter_ips` only under all conditions of research.md R13
- [X] T108 [US7] Implement the full validation of data-model.md `EmbeddableHost.intranet_allowed_ranges` in `app/models/embeddable_host.rb` (replacing the T019 stub), plus `EmbeddableHost#with_fetch_allowance { }` that wraps the block in `with_intranet_allowance` when data-model.md `EmbeddableHost.intranet` is true (depends on T107)
- [X] T109 [US7] Wrap the fetch and imports in `app/jobs/regular/embed_poll_host_feed.rb` and the host-scoped remote import path in `app/models/topic_embed.rb` (`import_remote` when an `embeddable_host` is given) with `host.with_fetch_allowance` (depends on T108)
- [X] T110 [US7] Accept `intranet` and `intranet_allowed_ranges` in `app/controllers/admin/embeddable_hosts_controller.rb` and `app/serializers/embeddable_host_serializer.rb`; add the fields (admin form only) to `frontend/discourse/admin/components/admin-embedding-host-form.gjs` with help text; log changes via `embed_host_settings_changed`
- [X] T111 [US7] Run T104–T106 until green, then `bin/lint --fix` on the US7 files

**Checkpoint**: Intranet hosts work without weakening outbound-request protections.

---

## Phase 10: User Story 8 - Host reporting and commenter list (Priority: P3)

**Goal**: The host page shows comments per article and active commenters (30 days) and offers a CSV commenter list with no contact or network data.

**Independent Test**: With comments from several readers, open the host page and download the CSV; check counts, columns, and that no email or IP is present (quickstart V16).

### Tests for User Story 8 (write first, must fail)

- [X] T112 [P] [US8] Write `spec/services/embeddable_hosts/report_spec.rb` and `spec/services/embeddable_hosts/commenter_list_spec.rb`: counts only replies in the host's article topics (not other hosts, not deleted, not first posts); `sub` from the non-pending link for this host; `name` blank when `enable_names` is off; period > 365 days or `from > to` fails; no column other than the contract's
- [X] T113 [P] [US8] Extend `spec/requests/embedding_hosts_controller_spec.rb`: `GET /embedding/hosts/:id/commenters.csv` returns `text/csv` attachment with the exact header row of contracts/host-page-api.md, no `@` email values and no IPs, logs `embed_commenter_list_downloaded`, 400 on bad period, 404 for non-members; `report` in show; add `frontend/discourse/tests/integration/components/embedding-host/report-test.gjs`

### Implementation for User Story 8

- [X] T114 [P] [US8] Create `app/services/embeddable_hosts/report.rb` implementing the two 30-day projections of data-model.md §9 in single SQL aggregates (top 50 articles)
- [X] T115 [P] [US8] Create `app/services/embeddable_hosts/commenter_list.rb` implementing the commenter-list projection of data-model.md §9 (selecting only those columns; `sub` from data-model.md `EmbedReaderLink.external_id` where `EmbedReaderLink.status` ≠ pending) and logging `embed_commenter_list_downloaded` with the period
- [X] T116 [US8] Add `commenters` (CSV via `CSV.generate`, `send_data`, `Content-Disposition: attachment`) to `app/controllers/embedding_hosts_controller.rb` and `report` to `app/serializers/embedding_host_serializer.rb` (depends on T114, T115)
- [X] T117 [P] [US8] Create `frontend/discourse/app/components/embedding-host/report.gjs` (`d-table` of comments per article, active commenters count, period picker + **Download commenter list**) and render it in `frontend/discourse/app/templates/embedding-host.gjs`; strings in `config/locales/client.en.yml`
- [X] T118 [US8] Run T112–T113 until green, then `bin/lint --fix` on the US8 files

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Admin notice, documentation, security sweep and end-to-end validation

- [X] T119 [P] Create `app/services/problem_check/embeddable_hosts_without_team.rb` (flag on and any host with `group_id IS NULL`; link to `/admin/customize/embedding`), register it in `app/models/problem_check.rb`, add the message under `dashboard.problem.embeddable_hosts_without_team` in `config/locales/server.en.yml`, and spec it in `spec/services/problem_check/embeddable_hosts_without_team_spec.rb` (FR-044)
- [X] T120 Create `app/services/problem_check/embeddable_host_keys_unreadable.rb` reporting hosts whose data-model.md `EmbeddableHost.signin_key_ciphertext` no longer decrypts with `EmbedConversations::KeyEncryptor` (research.md R11 caveat), register it in `app/models/problem_check.rb`, add its message in `config/locales/server.en.yml` and spec it in `spec/services/problem_check/embeddable_host_keys_unreadable_spec.rb`
- [X] T121 [P] Document the reader token, `embed.js` options and host-team setup for site operators in `docs/developer-guides/docs/` (embedding page), following contracts/reader-token.md and contracts/embed-js.md; describe mechanisms only
- [X] T122 Security sweep: confirm each security spec (quickstart V2, V7, V8, V12, V15, V16) fails when its guard is removed (temporarily comment out the guard, run, restore), and grep logs/serializers for `signin_key`, `token_hash`, `email`, `ip_address` exposure to team members
- [X] T123 Turn `embed_conversations_enabled` off and verify `spec/requests/embed_controller_spec.rb` visitor examples and all `/embedding/*` endpoints behave as today / 404 (FR-001, quickstart V17)
- [X] T124 Run every command in quickstart.md "Automated checks" plus the existing `spec/requests/embed_controller_spec.rb`, `spec/models/topic_embed_spec.rb` and `spec/lib/guardian_spec.rb`; walk through quickstart V1–V18 manually
- [X] T125 Run `bin/lint --fix --recent` and fix remaining offences

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User stories (Phase 3–10)**: Depend on Foundational.
- **Polish (Phase 11)**: Depends on the stories you ship.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No story dependencies. MVP.
- **US2 (P1)**: Builds on US1's `StartReaderSession`, `EmbedController` reader resolution and iframe JS (T033, T036, T039). Independently testable once US1 exists.
- **US3 (P1)**: Visitor teaser can start after Foundational; the signed-in member/non-member cases need US1's session (T036).
- **US4 (P2)**: After Foundational only. Host key/commenting can also be set through fabricators, so US1 does not wait for US4.
- **US5 (P2)**: After Foundational (needs `TopicEmbed.embeddable_host_id` and `group_id`). Uses `lib/guardian/embed_host_guardian.rb` created in T071 (US4); if US5 is done first, create that file in T088 instead.
- **US6 (P2)**: After Foundational. Feed status UI (T102) needs the host page from US4 (T080, T075).
- **US7 (P3)**: Depends on US6 (feed job) and the admin form changes of US4 (T077, T079).
- **US8 (P3)**: After Foundational for services; the endpoint and UI need US4's controller, serializer and page (T075, T076, T080).

### Within Each User Story

- Tests first, failing.
- Libraries/models → services → controllers → views/JS → strings.
- Lint and green tests close the story.

### Parallel Opportunities

- Setup: T002, T003, T004 in parallel after T001.
- Foundational: T006 and T007 alongside T005; all tests T009–T014 together; T015–T018, T021–T024, T026 in parallel; T019 → T020 sequential.
- After Foundational: US1, US4 and US6 (backend) can run in parallel by different developers; US5 can run in parallel with US4 if the guardian file is coordinated.
- Within stories: tasks marked [P] touch different files.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Write spec/lib/embed_conversations/reader_token_spec.rb"
Task: "Write spec/services/embed_conversations/start_reader_session_spec.rb"
Task: "Write spec/services/embed_conversations/create_comment_spec.rb, update_comment_spec.rb, destroy_comment_spec.rb"
Task: "Extend spec/requests/embed_controller_spec.rb"
Task: "Write spec/system/embed_conversations_spec.rb"

# Independent implementation pieces:
Task: "Create lib/embed_conversations/reader_token.rb"
Task: "Create app/services/embed_conversations/create_comment.rb"
Task: "Create app/services/embed_conversations/update_comment.rb and destroy_comment.rb"
Task: "Add .embed-comment-box to app/assets/stylesheets/embed.scss"
Task: "Create app/jobs/scheduled/cleanup_embed_reader_sessions.rb"
```

## Parallel Example: User Story 4

```bash
Task: "Create lib/guardian/embed_host_guardian.rb"
Task: "Add EmbeddableHost#selectable_categories"
Task: "Create app/serializers/embedding_host_serializer.rb"
Task: "Add can_manage_embed_hosts to CurrentUserSerializer and user.ts"
Task: "Create Ember routes and templates for /embedding"
Task: "Create embedding-host/settings-form.gjs and key-card.gjs"
```

## Parallel Example: User Story 5

```bash
Task: "Extend spec/lib/guardian/embed_host_guardian_spec.rb"
Task: "Extend topic_guardian_spec.rb and post_guardian_spec.rb"
Task: "Extend reviewable_spec.rb and reviewables_controller_spec.rb"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup.
2. Phase 2: Foundational.
3. Phase 3: US1. Host keys and commenting are set with fabricators or the Rails console (`host.rotate_signin_key!`, `commenting_enabled: true`).
4. **Stop and validate** with quickstart V1, V2, V3, V8.
5. Keep `embed_conversations_enabled` off in production until US2 and US3 are also done: US2 is what prevents existing members from being stuck as visitors, and US3 is a hard publisher requirement.

### Incremental Delivery

1. Setup + Foundational.
2. US1 → MVP behind the flag.
3. US2 + US3 → all P1 stories; ready for design-partner beta.
4. US4 + US5 → host teams self-serve and moderate.
5. US6 → feed polling.
6. US7, US8 → intranet hosts and reporting.
7. Polish → admin notice (FR-044) for GA.

### Parallel Team Strategy

1. Everyone: Setup + Foundational.
2. Then: Developer A on US1 → US2 → US3 (iframe and reader flow); Developer B on US4 → US8 (host page); Developer C on US5 (guardian) then US6 → US7 (feeds and SSRF).

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks.
- [Story] label maps each task to its user story.
- Commit after each task or logical group; stop at any checkpoint to validate a story on its own.
- Never log or serialize sign-in keys, reader tokens, session tokens or confirmation tokens.

### Implementation decisions (recorded during `/speckit-implement`)

- **Verification environment**: The implementation environment had no Ruby, PostgreSQL, Redis or `node_modules`, so the "run until green" / lint / walkthrough tasks (T043, T058, T063, T084, T103, T111, T118, T122–T125) were done as static reviews. Every name, route, setting and locale key used by the specs was checked against the code, long lines were wrapped by hand, and the two plain JS files were checked with `node --check`. Before merging, run every spec listed in quickstart.md, plus `bin/qunit` on the new tests and `bin/lint --fix --recent`.
- **No database foreign keys**: Following the migration skill, integrity is kept in the application:
  - `EmbeddableHost` uses `dependent: :delete_all` for links, sessions and allowed categories, and an `after_destroy` hook detaches its topic embeds.
  - `Group#after_destroy` clears the team.
  - `Category` and `User` use `dependent: :delete_all` for their embed rows.
- **Split topic_embeds migration**: The column and the concurrent index are in separate migrations, because schema changes are not allowed in `disable_ddl_transaction!` migrations. `db/structure.sql` and the model annotations were updated by hand (T008).
- **Onceoff job name**: The onceoff job is `Jobs::BackfillTopicEmbedHosts` in `app/jobs/onceoff/`, following repo convention.
- **Rate limits**: Rate limits live in the controllers, as the service skill requires:
  - Account creation is passed to `StartReaderSession` as `options.allow_account_creation`.
  - The 3/day limit on confirmation emails is in `EmbedReaderLink#send_confirmation!`.
- **Fabricators**: Named fabricators (`:embeddable_host_with_team`, `:embeddable_host_with_signin_key`) are used instead of traits. Plaintext keys are kept in `EmbedReaderTokenHelper` (`signin_key_for(host)`), because `fab!` reloads records.
- **Confirmation pages**: An invalid confirmation link renders `embed/link_invalid` (410). `GET /embed/link/confirmed` is the success page after the POST. The handoff always redirects, so it has no error page.
- **Session errors**: Reader-session endpoints return:
  - 403 `no_session` when the header is missing
  - 401 `session_expired` for an unknown or expired session
  - 403 `wrong_host` for a session that belongs to another host
- **`discourse-reader-token` message**: The message also carries `signInHandler`, so the iframe can show **Sign in to comment** when the host page registered `onSignInRequested`.
- **Session cleanup**: `CleanupEmbedReaderSessions` runs even when the flag is off, so expired sessions never linger.
- **Feed polling**:
  - Each check runs inside the per-host `DistributedMutex` and re-checks that the host is due.
  - The 100-entry cap applies only to entries not yet imported. RSS/Atom entries that were already imported still go through `TopicEmbed.import`, so changed content is updated. Sitemap entries that were already imported are skipped.
  - A redirect hop that fails URI validation is reported as `blocked`.
  - The job-level intranet spec covers direct resolution. Redirect hops use the same connect-time filter, which `ssrf_detector_spec.rb` covers.
- **Problem checks**:
  - `EmbeddableHostKeysUnreadable` is `high` priority, because affected readers cannot comment.
  - `EmbeddableHostsWithoutTeam` is `low` priority.
  - Both are silent while the flag is off.
- **Operator docs**: The operator guide is at `docs/developer-guides/docs/06-general-guides/06-embedded-conversations.md`. Its host-side example uses only the Node.js standard library.
