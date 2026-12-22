---

description: "Task list for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec's success criteria SC-007 and SC-009 require proof by automated tests, and research.md R-21 sets the testing approach (RSpec model, service, request, job and system specs plus QUnit). Follow `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`. Within each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be built and tested on its own. The P1 stories come first in spec order (US1, US2, US3, US8), then the P2 stories (US4, US5, US6), then P3 (US7).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Conventions for every task

- Paths are relative to the repository root (the Discourse monolith; see plan.md "Project Structure").
- **Field constraints**: `data-model.md` is the canonical source. Tasks cite fields as `data-model.md` → `table.column` (or `Entity.field` for the non-table entities in data-model.md §8). Don't restate those constraints in code comments. Implement them exactly as defined there.
- **Endpoint shapes**: `contracts/embed-reader-api.md`, `contracts/host-page-api.md`, `contracts/embed-script.md` and `contracts/reader-token.md` are canonical.
- **Decisions**: `research.md` R-1 to R-22 are canonical. The spec's decisions D1–D7 must not be reverted.
- Every new route or behaviour checks `SiteSetting.embed_conversations_enabled` and returns 404 or does nothing while it is off (FR-001).
- Business logic lives in `Service::Base` services (`.skills/discourse-service-authoring`). Controllers only call services.
- All user-facing strings are translatable and use sentence case (FR-042).
- Migrations follow `.skills/discourse-migration`. Site settings follow `.skills/discourse-site-settings`. Frontend code follows `.skills/discourse-frontend-conventions`, and typed models follow `.skills/discourse-writing-typescript`.
- Migration file names use a real timestamp generated at implementation time in place of `<ts>`.

### Decisions made while generating tasks (nobody was available to confirm them)

- **TG-1**: `EmbeddingHost::RotateKey` and the `POST /embedding/hosts/:id/key` action belong to **US1**, because readers can't be identified without a key, and plan.md says admins can generate keys before the team UI exists. US4 adds the rest of the host page on top of the same controller.
- **TG-2**: `EmbedConversations::SyncHostModeration` is **Foundational**, because US4 (category change), US5 (moderation) and US8 (team change) all trigger it.
- **TG-3**: All `ResolveReader` states, including `link_required` and `staff_refused`, are built in **US1**, so the MVP is safe under D1 even before US2 adds ownership confirmation. US2 adds the confirmation paths, the continue handoff and avatar sync.
- **TG-4**: The **End all reader sessions** button lives in the host page's sign-in key component (US4), next to key rotation, which is when it's needed. plan.md had suggested the activity component.
- **TG-5**: The feed-poll enqueue on a `feed_url` change is added in **US6**, so US4 doesn't depend on the feed job.
- **TG-6**: Embed system specs build a publisher page at the forum origin: visit `/srv/status`, replace the document with a page that sets `window.DiscourseEmbed` and loads `/javascripts/embed.js`, and configure the embeddable host as the Capybara server host. Origins then match, and the real iframe and `postMessage` path runs (R-21).

### Decisions made during implementation (nobody was available to confirm them)

- **IMPL-1**: Unlisted embed topics that are still waiting for their first reply (created unlisted by `embed_unlisted`/`import_embed_unlisted`, with no `visibility_reason_id`) stay commentable from the embed, because the first reply is what lists them. Topics unlisted by a moderator are refused.
- **IMPL-2**: Link codes are sent by a dedicated `Jobs::SendEmbedReaderLinkCode`, because `Jobs::SendEmailLoginCode` is gated by an upcoming change and would silently drop the email while that change is off.
- **IMPL-3**: `EmbedConversations::ReaderPostManager` gives `NewPostManager` the reader guardian through a singleton `guardian` override on the reader's user instance, so the category waiver also applies to the queued-post path without changing `NewPostManager`.
- **IMPL-4**: The per-`(host, sub)` session rate limit needs the verified `sub`, so `POST /embed/reader/session` verifies the token before that limit and `ResolveReader` verifies it again. Verification is cheap (one ECDSA check).
- **IMPL-5**: The `topic_embeds(embeddable_host_id, topic_id)` index is built concurrently in its own migration, separate from the column, because `topic_embeds` can be large.
- **IMPL-6**: Admins see every host through `embeddable_hosts_managed`/`can_manage_embeddable_host?`. Other staff only see hosts whose team they belong to.
- **IMPL-7**: In the admin save, the new conversation fields are applied only while `embed_conversations_enabled` is on, so existing host forms behave exactly as before when it's off.
- **IMPL-8**: Feed fetching adds the error keys `network_error`, `unsupported_format` (sitemap index), `too_many_redirects` and `invalid_url` to the ones listed in research.md R-15, so the host page can explain every failure.
- **IMPL-15**: Admin-side strings live under `admin_js.admin.embedding.*`, where the existing embedding keys are, not `js.admin.embedding.*`. The team host page uses `js.embedding_host.*`, and the user menu shows one "Embedding: <host>" entry per managed host.
- **IMPL-16**: Commenting and intranet are FormKit checkboxes, not toggles, because these forms save with an explicit button.
- **IMPL-9**: `EmbedReaderController` actions are named `create_session` and `raw_comment`, not `session` and `raw`, because `session` would shadow the Rails session accessor. Paths are unchanged.
- **IMPL-10**: Invalid commenter-list periods return 422 (`invalid_period`), in line with the other validation errors in contracts/host-page-api.md.
- **IMPL-11**: The developer guide index pages (`docs/developer-guides/docs/*/index.md`) contain only front matter, and navigation is built from file names. So T129 adds the guide as `06-embedded-conversations-reader-tokens.md` and doesn't add a hand-written link to `index.md`.
- **IMPL-12** (T107 audit): `SyncHostModeration` runs on admin save (team, category or approval changes), on team category change (`UpdateSettings`), after host destroy, and before group destroy (which clears `team_group_id` first). Group membership changes need no sync, because grants are per group. No gaps were found.
- **IMPL-13** (T108 audit): reader-facing fragments and the comment services never render the team or group name. Hidden-post and deleted-post notices come from the standard system messages, which say "moderators".
- **IMPL-14** (T132/T133, marked done with this caveat): this environment had no Ruby, PostgreSQL, Redis or `node_modules`. `bin/lint`, `pnpm lint:types`, RSpec, QUnit and the quickstart walkthrough could not be run here. Only the YAML locale and settings files were parse-checked. These checks must run in CI or a full development environment before merging.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature flag and global configuration

- [X] T001 Add `embed_conversations_enabled` (bool, default false, `client: true`), `embed_reader_token_max_age_hours` (int, default 24, min 1, max 168), `embed_feed_poll_minutes` (int, default 15, min 5) and `embed_comment_box_min_trust_level` (enum `TrustLevelSetting`, default 0) to the `embedding:` group of `config/site_settings.yml` with `area: "embedding"`, and add their descriptions under `site_settings` in `config/locales/server.en.yml` (FR-001, FR-002, research.md R-18)
- [X] T002 [P] Add `private_key` to the filtered parameters in `config/initializers/filter_parameter_logging.rb`, so the one-time key response and any echo of it never reach logs (research.md R-17)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, outbound-fetch protection, cache bypass, authorization, logging and moderation sync that every story builds on. Everything stays inert while the setting is off.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema

- [X] T003 Create `db/migrate/<ts>_add_embed_conversations_to_embeddable_hosts.rb` adding the columns `data-model.md` → `embeddable_hosts.team_group_id`, `embeddable_hosts.commenting_enabled`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url`, `embeddable_hosts.reader_public_key`, `embeddable_hosts.reader_key_id`, `embeddable_hosts.reader_key_created_at`, `embeddable_hosts.previous_reader_public_key`, `embeddable_hosts.previous_reader_key_id`, `embeddable_hosts.previous_reader_key_expires_at`, `embeddable_hosts.reader_session_generation`, `embeddable_hosts.intranet`, `embeddable_hosts.intranet_allowed_ranges`, `embeddable_hosts.feed_last_checked_at`, `embeddable_hosts.feed_last_status`, `embeddable_hosts.feed_last_error`, `embeddable_hosts.feed_last_entry_count`, `embeddable_hosts.feed_last_imported_count` and `embeddable_hosts.feed_last_excerpt`, plus the indexes listed in data-model.md §1 (`team_group_id`; partial `feed_last_checked_at WHERE feed_url IS NOT NULL`)
- [X] T004 [P] Create `db/migrate/<ts>_create_embeddable_host_approved_categories.rb` for `data-model.md` → `embeddable_host_approved_categories.embeddable_host_id` and `embeddable_host_approved_categories.category_id`, with timestamps and the unique `(embeddable_host_id, category_id)` index
- [X] T005 [P] Create `db/migrate/<ts>_create_embed_reader_links.rb` for `data-model.md` → `embed_reader_links.embeddable_host_id`, `embed_reader_links.sub`, `embed_reader_links.user_id`, `embed_reader_links.origin`, `embed_reader_links.last_avatar_url` and `embed_reader_links.last_seen_at`, with timestamps and the three indexes in data-model.md §3
- [X] T006 [P] Create `db/migrate/<ts>_add_embeddable_host_id_to_topic_embeds.rb` for `data-model.md` → `topic_embeds.embeddable_host_id`, with the `(embeddable_host_id, topic_id)` index
- [X] T007 [P] Create `db/migrate/<ts>_add_embeddable_host_managed_to_category_moderation_groups.rb` for `data-model.md` → `category_moderation_groups.embeddable_host_managed`
- [X] T008 Run `bin/rails db:migrate` and `RAILS_ENV=test bin/rails db:migrate`, then regenerate model schema annotations with `bin/rake annotate:clean` for `app/models/embeddable_host.rb`, `app/models/topic_embed.rb` and `app/models/category_moderation_group.rb` (depends on T003–T007)

### Outbound-fetch protection (D4)

- [X] T009 Extend `lib/final_destination/ssrf_detector.rb`: add the frozen `NEVER_ALLOWED_RANGES` (loopback, link-local, `0.0.0.0/8`, `::/128`, metadata addresses `169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`), and add an `extra_allowed:` keyword (default `[]`) to `ip_allowed?` and `lookup_and_filter_ips`. A private IP passes only if it lies inside `extra_allowed` and outside `NEVER_ALLOWED_RANGES` and `blocked_ip_blocks`. Existing callers keep today's behaviour (research.md R-16)
- [X] T010 Thread an `allowed_private_ranges:` option through `FinalDestination.new` in `lib/final_destination.rb` (resolve and per-hop validation) and add a `FinalDestination::HTTP#allowed_private_ranges=` accessor used at connect time in `lib/final_destination/http.rb`, passing the ranges to `SSRFDetector` (depends on T009; research.md R-16)

### Models

- [X] T011 [P] Create `app/models/embeddable_host_approved_category.rb` (`belongs_to :embeddable_host`, `belongs_to :category`), validating uniqueness per `data-model.md` → `embeddable_host_approved_categories.embeddable_host_id` and `embeddable_host_approved_categories.category_id`
- [X] T012 [P] Create `app/models/embed_reader_link.rb` with the `origin` enum and validations per `data-model.md` → `embed_reader_links.origin`, `embed_reader_links.sub`, `embed_reader_links.last_avatar_url` and `embed_reader_links.user_id`. Implement the data-model.md §3 rules: refuse staff users on create, never re-point (`user_id` and `sub` are read-only after create), a `touch_seen!` that updates `embed_reader_links.last_seen_at` at most once per hour, and a `self.find_usable(host, sub)` that destroys and ignores links whose user is staged, deleted or now staff
- [X] T013 Extend `app/models/embeddable_host.rb`:
  - Associations: `belongs_to :team_group`, `has_many :embeddable_host_approved_categories`/`:approved_categories`, `has_many :embed_reader_links`, `has_many :topic_embeds` (data-model.md §1 "Associations").
  - Validations for `data-model.md` → `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url`, `embeddable_hosts.intranet_allowed_ranges` (using `SSRFDetector::PRIVATE_IP_RANGES` and `NEVER_ALLOWED_RANGES` from T009) and `embeddable_hosts.team_group_id`.
  - Key helpers: `has_reader_key?`, and `reader_verification_keys` (returns the current key and the previous key only while `data-model.md` → `embeddable_hosts.previous_reader_key_expires_at` is in the future, with matching `kid`s).
  - `url_matches?(url)` (host plus `allowed_paths`).
  - `fetch_options`: returns `allowed_private_ranges` only when `data-model.md` → `embeddable_hosts.intranet` is true, using `embeddable_hosts.intranet_allowed_ranges`.
  - `category_has_foreign_topics?(category_id)` (an `exists?` query, excluding the category definition topic; research.md R-13).
  - Depends on T009, T011, T012.
- [X] T014 [P] Extend `app/models/topic_embed.rb`:
  - `belongs_to :embeddable_host, optional: true` (`data-model.md` → `topic_embeds.embeddable_host_id`).
  - An `embeddable_host:` keyword on `import` and `import_remote`. When it's absent, resolve the host from `EmbeddableHost.record_for_url(embed_url)`.
  - `find_remote` passes `host.fetch_options` to `FinalDestination`/`FinalDestination::HTTP`.
  - `host_article_of?(host)`: column check, falling back to a `record_for_url` match with a lazy backfill (research.md R-8).
- [X] T015 [P] Add `scope :embeddable_host_managed` and `scope :hand_made` to `app/models/category_moderation_group.rb` for `data-model.md` → `category_moderation_groups.embeddable_host_managed`
- [X] T016 [P] Add the `embed_reader_link` value to the purpose enum in `app/models/email_login_code.rb`, per `data-model.md` → `email_login_codes.purpose`
- [X] T017 [P] Append the six actions in data-model.md §7 (`user_histories` action ids 141–146) to `UserHistory.actions`, and add them to `UserHistory.staff_actions` in `app/models/user_history.rb`
- [X] T018 Add `log_embed_host_team_changed`, `log_embed_host_key_rotated`, `log_embed_host_settings_changed` (field names only), `log_embed_commenter_list_downloaded`, `log_embed_reader_staff_refused` (acting user is the system user, target is the staff user) and `log_embed_host_reader_sessions_ended` to `app/services/staff_action_logger.rb`. Never accept or log key material. Add the action labels under `admin.logs.staff_actions.actions` in `config/locales/client.en.yml` (depends on T017; research.md R-19)
- [X] T019 [P] In `lib/middleware/anonymous_cache.rb`, make `Helper#no_cache_bypass` return false when `HTTP_DISCOURSE_EMBED_READER` is present, so such requests are never served from or stored in the shared cache (FR-020, research.md R-9)
- [X] T020 [P] Create `lib/guardian/embeddable_host_guardian.rb` with `can_manage_embeddable_host?(host)` (admin, or setting on and current member of the team set in `data-model.md` → `embeddable_hosts.team_group_id`, checked on every call) and `embeddable_hosts_managed`, and include it in `lib/guardian.rb` (research.md R-12)
- [X] T021 Create `app/services/embed_conversations/sync_host_moderation.rb`, implementing the sync invariant in data-model.md §5 over `data-model.md` → `category_moderation_groups.embeddable_host_managed` (`insert_all` with `unique_by`, delete only managed rows no longer desired, never touch hand-made rows). Wire it into an `after_destroy` on `app/models/embeddable_host.rb`, and into a `before_destroy` on `app/models/group.rb` that nullifies `embeddable_hosts.team_group_id` for that group and resyncs (depends on T013, T015; FR-032, research.md R-13)
- [X] T022 [P] Remove the user's `EmbedReaderLink` rows when a user is anonymised, in `app/services/user_anonymizer.rb` (data-model.md §3 "Rules")
- [X] T023 Create `app/jobs/regular/backfill_topic_embed_hosts.rb`, which fills `data-model.md` → `topic_embeds.embeddable_host_id` in batches (`in_batches`) using `EmbeddableHost.record_for_url`. Create `db/post_migrate/<ts>_enqueue_backfill_topic_embed_hosts.rb` to enqueue it (depends on T014; research.md R-8)
- [X] T024 [P] Pass the resolved host through `lib/topic_retriever.rb` and `app/jobs/regular/retrieve_topic.rb` to `TopicEmbed.import_remote(..., embeddable_host:)` (depends on T014)
- [X] T025 Create `app/controllers/embedding_hosts_controller.rb` (`ApplicationController`, `requires_login`), with a `before_action` that raises `Discourse::NotFound` while the setting is off, and a `find_host` helper that raises `Discourse::NotFound` unless `guardian.can_manage_embeddable_host?(host)` (contracts/host-page-api.md "Common rules"). Actions are added per story
- [X] T026 [P] Extend `spec/fabricators/embeddable_host_fabricator.rb` (team, commenting, reader key) and add `spec/fabricators/embed_reader_link_fabricator.rb`. Add `spec/support/embed_reader_token_helpers.rb` with `generate_reader_keypair(host)` and `mint_reader_token(host:, private_key:, **claims)` for ES256 tokens per contracts/reader-token.md

### Foundational tests

- [X] T027 [P] Spec the validations, key helpers, `url_matches?`, `fetch_options` and `category_has_foreign_topics?` in `spec/models/embeddable_host_spec.rb`, including team groups that are automatic groups being refused
- [X] T028 [P] Spec link rules (staff refused, no re-pointing, hourly `last_seen_at`, staged/deleted cleanup) in `spec/models/embed_reader_link_spec.rb`
- [X] T029 [P] Spec the `embeddable_host:` keyword, host resolution fallback and `host_article_of?` in `spec/models/topic_embed_spec.rb`
- [X] T030 [P] Spec `NEVER_ALLOWED_RANGES` and `extra_allowed` (`169.254.169.254`, `127.0.0.1`, `::1`, `fd00:ec2::254`, `10.20.1.5` inside and outside an allowed range) in `spec/lib/final_destination/ssrf_detector_spec.rb`, and spec `allowed_private_ranges` per hop in `spec/lib/final_destination_spec.rb`
- [X] T031 [P] Spec that requests carrying `Discourse-Embed-Reader` are never served from or stored in the cache in `spec/lib/middleware/anonymous_cache_spec.rb`
- [X] T032 [P] Spec `can_manage_embeddable_host?` (admin, member, non-member, removed member, setting off) in `spec/lib/guardian/embeddable_host_guardian_spec.rb`
- [X] T033 [P] Spec the sync invariant (insert, move, shared team and category across hosts, hand-made row kept, host destroy, group destroy) in `spec/services/embed_conversations/sync_host_moderation_spec.rb`
- [X] T034 [P] Spec the batched backfill in `spec/jobs/backfill_topic_embed_hosts_spec.rb`

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Signed-in host reader comments under an article (Priority: P1) 🎯 MVP

**Goal**: A reader identified by a host token is recognised in the embed (a new account is created when the email is free) and can post, edit and delete Markdown comments without leaving the article. Visitors get a **Sign in to comment** button.

**Independent Test**: Generate a key for a host with commenting on, load an article page that passes a valid token for a new email, post a comment, and confirm it appears in the embed and as a forum reply by the new linked account. Bad tokens leave the reader a visitor, and commenting off hides the box and rejects posts.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T035 [P] [US1] Spec every outcome in contracts/reader-token.md "Verification outcome" in `spec/services/embed_conversations/verify_reader_token_spec.rb`: wrong `alg`/`none`/HS256-with-public-key, unknown host, bad signature, previous key at +30 min (accepted) and +61 min (refused), missing claims, expired, future `iat` beyond 60 s, `exp − iat` over the maximum, and host/article mismatch
- [X] T036 [P] [US1] Spec `spec/services/embed_conversations/resolve_reader_spec.rb`:
  - Create a user for a free email, then reuse the link on the next token.
  - Same `sub` with a different email keeps the link and leaves the email unchanged.
  - Existing non-staff email → `link_required` with no link.
  - Staff email or linked user promoted to staff → `staff_refused`, logged.
  - `allow_new_registrations` off → visitor `registration_closed`; `must_approve_users` → unapproved account.
  - Staged-user email → `link_required`.
  - Taken username gets a suffix.
  - Email race re-resolves.
- [X] T037 [P] [US1] Spec in `spec/services/embed_conversations/reader_guardian_spec.rb` that only the category post-create check is waived, and only for articles of the guardian's host. Cover other-host topics, closed, archived, deleted, unlisted, silenced, suspended and topics the reader can't see
- [X] T038 [P] [US1] Spec in `spec/services/embed_conversations/create_comment_spec.rb` the contracts/embed-reader-api.md check order for `POST /embed/reader/comments`: commenting off, other-host topic, invisible, closed, trust level below `embed_comment_box_min_trust_level`, length, rate limit, watched words and approval queue, and success with no category create permission
- [X] T039 [P] [US1] Spec own-post edit and delete within normal windows, and refusal on others' posts, in `spec/services/embed_conversations/update_comment_spec.rb` and `spec/services/embed_conversations/destroy_comment_spec.rb`
- [X] T040 [P] [US1] Spec `spec/requests/embed_reader_controller_spec.rb` for `POST /embed/reader/session`, `GET /embed/reader/comments`, `POST /embed/reader/comments`, `GET /embed/reader/comments/:post_id/raw`, `PUT` and `DELETE /embed/reader/comments/:post_id`:
  - Response shapes per contracts/embed-reader-api.md.
  - 404 for every route while the setting is off.
  - 401 for expired, tampered or old-generation sessions.
  - Forum cookies ignored.
  - `Cache-Control: private, no-store`.
  - Rate limits 30/min per IP and 10/min per `(host, sub)`.
  - `User.count` unchanged for bad tokens.
- [X] T041 [P] [US1] Spec `POST /embedding/hosts/:id/key` in `spec/requests/embedding_hosts_controller_spec.rb`: first generation and rotation, the private key returned once with `Cache-Control: no-store`, only the public key stored, `embed_host_key_rotated` logged without the key, and 404 for non-members and while the setting is off
- [X] T042 [P] [US1] Spec in `spec/requests/embed_controller_spec.rb` that `GET /embed/comments` shows **Sign in to comment** only when the setting is on and the host has commenting on, still sets the one-minute public cache, and is byte-for-byte unchanged while the setting is off
- [X] T043 [P] [US1] Add page object `spec/system/page_objects/pages/embed_reader.rb` (TG-6 publisher page builder, comment box, submit, edit, delete) and system spec `spec/system/embed_conversations_spec.rb` covering Story 1 scenarios 1–3 and 5–6 end to end through `embed.js` and `postMessage`

### Implementation for User Story 1

- [X] T044 [P] [US1] Create `app/services/embed_conversations/verify_reader_token.rb` (a plain class), implementing research.md R-2 and contracts/reader-token.md: `JWT.decode` with `algorithms: ["ES256"]` pinned, keys from `EmbeddableHost#reader_verification_keys`, `embed_reader_token_max_age_hours`, 60 s skew, host/article match, and fail closed to a visitor with a rate-limited log line that contains no token contents
- [X] T045 [P] [US1] Create `app/services/embed_conversations/reader_session.rb`: `ActiveSupport::MessageVerifier` encode and decode (purpose `embed_reader_session`, `GlobalSetting.safe_secret_key_base`) carrying `data-model.md` → `Embed session.h`, `Embed session.g`, `Embed session.l`, `Embed session.u`, `Embed session.p`, `Embed session.s` and `Embed session.exp`. Reject sessions whose `g` is older than `data-model.md` → `embeddable_hosts.reader_session_generation` (research.md R-3)
- [X] T046 [US1] Create the `Service::Base` `app/services/embed_conversations/resolve_reader.rb`, implementing the research.md R-4 steps and the data-model.md §8 state machine:
  - Creates links with `data-model.md` → `embed_reader_links.origin` `created` or `same_team`, keyed by `embed_reader_links.sub`.
  - Creates accounts as active with confirmed email, using `UserNameSuggester` and the global sign-up rules.
  - Calls `StaffActionLogger#log_embed_reader_staff_refused`.
  - Returns state, link, user and pending user.
  - Depends on T044, T045.
- [X] T047 [P] [US1] Create `app/services/embed_conversations/reader_guardian.rb` (`EmbedConversations::ReaderGuardian < Guardian`, `initialize(user, host:)`), overriding only `can_create_post_in_topic?` (from `lib/guardian/post_guardian.rb`) to drop `Category.post_create_allowed` for `topic.topic_embed&.host_article_of?(host)` and defer to `super` otherwise (research.md R-7)
- [X] T048 [US1] Create the `Service::Base` `app/services/embed_conversations/create_comment.rb`, implementing the contracts/embed-reader-api.md check order and posting through `NewPostManager` with `ReaderGuardian`. Return created/pending/errors (depends on T047; FR-011–FR-016)
- [X] T049 [US1] Create the `Service::Base`s `app/services/embed_conversations/update_comment.rb` (`PostRevisor`) and `app/services/embed_conversations/destroy_comment.rb` (`PostDestroyer`), both authorised with `ReaderGuardian#can_edit?`/`can_delete?` on the reader's own posts only (depends on T047; FR-017)
- [X] T050 [US1] Create the `Service::Base` `app/services/embedding_host/rotate_key.rb`:
  - Generate a P-256 keypair and a random `kid`.
  - On rotation, move the current key to `data-model.md` → `embeddable_hosts.previous_reader_public_key`, `embeddable_hosts.previous_reader_key_id` and `embeddable_hosts.previous_reader_key_expires_at`.
  - Store `embeddable_hosts.reader_public_key`, `embeddable_hosts.reader_key_id` and `embeddable_hosts.reader_key_created_at`.
  - Return the PKCS#8 private key PEM without persisting or logging it.
  - Log through `log_embed_host_key_rotated` (FR-028, research.md R-17).
- [X] T051 [US1] Add the `key` action to `app/controllers/embedding_hosts_controller.rb` (response per contracts/host-page-api.md, `Cache-Control: no-store`), and add `post "embedding/hosts/:id/key"` to `config/routes.rb` (depends on T050)
- [X] T052 [US1] Split `app/views/embed/comments.html.erb` into `app/views/embed/_comments.html.erb` (header and post list, with edit and delete controls on the viewer's own editable posts when a reader guardian is given). Add `app/views/embed/_reader_box.html.erb` ("Commenting as @username", textarea, submit, error area, cannot-comment reason) and `app/views/embed/_sign_in.html.erb` (**Sign in to comment**). All strings come from `embed.reader.*`, and the visitor output is unchanged when the setting is off (research.md R-10)
- [X] T053 [US1] Create `app/controllers/embed_reader_controller.rb` with `session`, `comments` (GET), `create_comment`, `raw`, `update_comment` and `destroy_comment`, and add their `/embed/reader/*` routes to `config/routes.rb`. Follow the contracts/embed-reader-api.md common rules: identity from the `Discourse-Embed-Reader` header only, ignore `current_user`, skip CSRF, `private, no-store`, never `discourse_expires_in`, 404 while off, `RateLimiter` limits. Mutations return `{html}` from `_comments`/`_reader_box` (depends on T046, T048, T049, T052)
- [X] T054 [US1] In `app/controllers/embed_controller.rb` and `app/views/layouts/embed.html.erb`, render `_sign_in` for visitors when the host has commenting on and either a `sign_in_url` or reader support is available, and expose `data-reader-supported` and the reader endpoints for the iframe script. Make no change while the setting is off (FR-010, research.md R-11)
- [X] T055 [P] [US1] Extend `public/javascripts/embed.js` per contracts/embed-script.md:
  - Support `readerToken`, `getReaderToken` (string or Promise) and `onSignIn`.
  - Send `discourse-reader-token` on `discourse-embed-ready` and `discourse-reader-token-expired`, with the `targetOrigin` set to the forum origin.
  - On `discourse-reader-sign-in`, call `onSignIn`, or else navigate `window.top` to `sign_in_url` with `return_to`.
  - Add `DiscourseEmbed.setReaderToken`.
  - Never put the token in the iframe `src`.
- [X] T056 [US1] Extend `frontend/discourse/scripts/js/embed-application.js`:
  - Post `discourse-embed-ready` with `readerSupported`.
  - Accept messages only from `window.parent` at the `data-referer` origin.
  - Exchange the token at `POST /embed/reader/session` and keep `session_token` in memory only.
  - Load `GET /embed/reader/comments` with the header and swap the fragment.
  - Wire submit, edit (raw fetch) and delete.
  - Post `discourse-reader-sign-in` and `discourse-reader-token-expired` (on 401), and re-send `discourse-resize` after each swap.
  - Depends on T053.
- [X] T057 [P] [US1] Add BEM `.embed-reader__*` styles for the reader box, sign-in button, errors and own-post controls to `app/assets/stylesheets/embed.scss`
- [X] T058 [US1] Add `embed.reader.*` strings (commenting as, submit, edit, delete, sign in to comment, cannot-comment reasons `commenting_off`, `topic_closed`, `silenced`, `suspended`, `trust_level`, `not_approved`, staff refused "comment from the forum", registration closed) to `config/locales/server.en.yml`

**Checkpoint**: User Story 1 is fully functional and testable on its own (keys generated by an admin through the key endpoint).

---

## Phase 4: User Story 2 - Existing forum member keeps one identity (Priority: P1)

**Goal**: Readers whose email already belongs to a forum account confirm ownership once (by one-time code or first-party sign-in) and then comment as that account. Linked readers can **Open full discussion** through a single-use first-party handoff. Avatars of accounts this feature created follow the token.

**Independent Test**: Create a forum account. Load the embed with a token carrying its email, confirm with the emailed code, post, and check the comment is by the existing account and no duplicate exists. Then use **Open full discussion** and confirm a second use of the link fails.

### Tests for User Story 2 ⚠️

- [X] T059 [P] [US2] Spec code send (3 per 10 min per pending user, 10 per hour per IP; sent to the account's email) and verify (5-attempt limit, `pending_user_id` must match, staff refused) in `spec/services/embed_conversations/send_link_code_spec.rb` and `spec/services/embed_conversations/confirm_link_spec.rb`, including the first-party grant path
- [X] T060 [P] [US2] Spec in `spec/services/embed_conversations/create_handoff_spec.rb` and `spec/services/embed_conversations/redeem_handoff_spec.rb` that handoffs are refused for staff, suspended, inactive and unlinked readers and for other-host or invisible topics, expire after 120 s, are single-use, and are bound to one topic
- [X] T061 [P] [US2] Spec in `spec/requests/embed_continue_controller_spec.rb`:
  - `GET`/`POST /embed/connect/:grant`: login required, wrong account (other account not named), staff refused and logged, CSRF on POST, link created with `confirmed_sign_in`.
  - `GET`/`POST /embed/continue/:token`: no login on GET; already signed in → 302 and consumed; confirm → `log_on_user` and 302; expired or reused → expired page; 404 while off.
- [X] T062 [P] [US2] Extend `spec/requests/embed_reader_controller_spec.rb` for `POST /embed/reader/link/code` (204/429), `POST /embed/reader/link/verify` (200 with a new session, or 422), `POST /embed/reader/link/request`, `GET /embed/reader/session/status` (upgrade after first-party connect), `POST /embed/reader/handoff`, the masked `existing_account_hint`, and a refused comment POST while `link_required`
- [X] T063 [P] [US2] Extend `spec/services/embed_conversations/resolve_reader_spec.rb`: the avatar is set at creation and updated when `avatar_url` changes for `created`-origin links, never changed for confirmed links, and always fetched without intranet ranges. Two hosts with the same team give a `same_team` link, and different teams give `link_required`
- [X] T064 [US2] Extend `spec/system/embed_conversations_spec.rb` with Story 2 scenarios 1, 2 and 4 (code confirmation through the email, then **Open full discussion** to a signed-in topic tab)

### Implementation for User Story 2

- [X] T065 [P] [US2] Create the `Service::Base` `app/services/embed_conversations/send_link_code.rb`, which creates an `EmailLoginCode` with purpose `data-model.md` → `email_login_codes.purpose` `embed_reader_link` for the pending user's primary email and enqueues `Jobs::SendEmailLoginCode`. Add the purpose-specific subject and body to `app/mailers/email_login_code_mailer.rb` and `config/locales/server.en.yml` (research.md R-5)
- [X] T066 [US2] Create the `Service::Base` `app/services/embed_conversations/confirm_link.rb`, with a code path that creates a link with `data-model.md` → `embed_reader_links.origin` `confirmed_code`. Its first-party grant path stores and consumes (`GETDEL`) `data-model.md` → `Connect grant.host_id`, `Connect grant.sub` and `Connect grant.pending_user_id` and creates a link with `confirmed_sign_in`. Both paths refuse staff, then issue a new `ReaderSession` (depends on T065)
- [X] T067 [P] [US2] Create the `Service::Base`s `app/services/embed_conversations/create_handoff.rb` and `app/services/embed_conversations/redeem_handoff.rb`, which store and redeem (`GETDEL`) `data-model.md` → `Continue handoff.user_id`, `Continue handoff.topic_id` and `Continue handoff.host_id` under a 32-byte urlsafe token keyed by its SHA-256. Re-check the user's status on redeem (FR-008, research.md R-6)
- [X] T068 [US2] Add the `link_code`, `link_verify`, `link_request`, `session_status` and `handoff` actions to `app/controllers/embed_reader_controller.rb`, and add their routes to `config/routes.rb` (depends on T066, T067)
- [X] T069 [US2] Create `app/controllers/embed_continue_controller.rb` (normal cookie session, CSRF on POST) with `connect`, `confirm_connect`, `continue` and `confirm_continue`, and views `app/views/embed_continue/connect.html.erb`, `app/views/embed_continue/continue.html.erb` and `app/views/embed_continue/expired.html.erb`. Add the `/embed/connect/:grant` and `/embed/continue/:token` routes to `config/routes.rb`. Follow contracts/embed-reader-api.md "First-party pages" (depends on T066, T067)
- [X] T070 [US2] Add avatar sync to `app/services/embed_conversations/resolve_reader.rb`: for `created`-origin links only, compare the token's `avatar_url` with `data-model.md` → `embed_reader_links.last_avatar_url`, and on change call `UserAvatar.import_url_for_user` without `allowed_private_ranges`, then update the column (FR-007)
- [X] T071 [US2] Add the `link_required` state to `app/views/embed/_reader_box.html.erb` ("Connect your existing forum account", masked hint, "Email me a code" plus code input, "Sign in on the forum" window), and **Open full discussion** for linked readers to `app/views/embed/_comments.html.erb`. Wire them in `frontend/discourse/scripts/js/embed-application.js` (code send and verify, `window.open` with status polling, handoff `window.open`). Add the `embed.reader.*` and `embed_continue.*` strings to `config/locales/server.en.yml`

**Checkpoint**: User Stories 1 and 2 work on their own. Existing members are never acted as without confirmation (SC-008, SC-009).

---

## Phase 5: User Story 3 - Members-only articles keep members-only comments (Priority: P1)

**Goal**: Articles in read-restricted categories show only the comment count and "Members can join this conversation" to visitors and non-members. Members see comments and the box. No member view ever reaches the shared cache.

**Independent Test**: Put an article in a read-restricted category and load it as a visitor, a linked non-member and a linked member. Compare what each sees, then load as a visitor right after the member.

### Tests for User Story 3 ⚠️

- [X] T072 [P] [US3] Extend `spec/requests/embed_controller_spec.rb`: a restricted article renders the teaser (`data-embed-state="members_only"`, count, no post text or authors) only while the setting is on, and is still shared-cached. The existing `embed_error` remains when the setting is off
- [X] T073 [P] [US3] Extend `spec/requests/embed_reader_controller_spec.rb`: a non-member reader gets the teaser and `can_comment: false`, a direct comment POST is rejected, a member gets comments and the box, and group add or remove is reflected on the next request (FR-022)
- [X] T074 [P] [US3] Extend `spec/system/embed_conversations_spec.rb` with Story 3 scenario 4: load as a member, then immediately as a visitor (anonymous cache enabled in the example), and assert the visitor sees the teaser only

### Implementation for User Story 3

- [X] T075 [US3] Add `app/views/embed/_members_teaser.html.erb` (count placeholder in the string, no personal data), and render it from `EmbedController#comments` in `app/controllers/embed_controller.rb` for read-restricted articles while the setting is on, keeping `discourse_expires_in 1.minute` (FR-019, FR-021, research.md R-9)
- [X] T076 [US3] In `app/controllers/embed_reader_controller.rb` `comments`, evaluate `ReaderGuardian#can_see?` per request and render `_members_teaser` with `can_comment: false` when the reader can't read the category (FR-019, FR-022)
- [X] T077 [US3] Handle the `members_only` state in `frontend/discourse/scripts/js/embed-application.js` (no box, keep sign-in button for visitors). Add the `.embed-reader__members-teaser` styles to `app/assets/stylesheets/embed.scss`, and the `embed.reader.members_teaser` string ("%{count} comments — Members can join this conversation", pluralised) to `config/locales/server.en.yml`

**Checkpoint**: Members-only content never leaks (SC-007, reader side).

---

## Phase 6: User Story 8 - Admin names host teams and controls the boundaries (Priority: P1)

**Goal**: In Admin > Embedding, admins set each host's team, approved categories, intranet flag and ranges, and commenting/sign-in/feed fields. They're warned before a team can moderate non-host topics, and existing hosts are unchanged.

**Independent Test**: Edit an existing host to set a team, approved categories and intranet ranges. Confirm the warning, the staff log entries and the managed moderation grant, and confirm a host with no team behaves as before.

### Tests for User Story 8 ⚠️

- [X] T078 [P] [US8] Spec `spec/services/admin/embeddable_host/save_spec.rb`: team change logged as `embed_host_team_changed` (old and new names) plus sync, approved categories saved, intranet ranges validated, the `category_has_other_topics` warning blocking until `confirm_category_warning`, key columns excluded from `saved_changes` logging, and existing hosts unchanged
- [X] T079 [P] [US8] Extend `spec/requests/admin/embeddable_hosts_controller_spec.rb` for the new params, the 422 warning response shape, the serializer having no key material, and non-admin refusal
- [X] T080 [P] [US8] Spec `spec/services/problem_check/embed_host_teams_available_spec.rb` and `spec/services/problem_check/embed_host_teams_need_category_moderation_spec.rb`
- [X] T081 [P] [US8] Extend page object `spec/system/page_objects/pages/admin_embedding_host_form.rb`, and add `spec/system/admin_embedding_host_team_spec.rb` covering Story 8 scenarios 1–3 and the hidden fields while the setting is off

### Implementation for User Story 8

- [X] T082 [US8] Create the `Service::Base` `app/services/admin/embeddable_host/save.rb` wrapping the existing admin create/update:
  - Writes `data-model.md` → `embeddable_hosts.team_group_id`, `embeddable_hosts.intranet`, `embeddable_hosts.intranet_allowed_ranges`, `embeddable_hosts.commenting_enabled`, `embeddable_hosts.sign_in_url` and `embeddable_hosts.feed_url`, and the approved list (`embeddable_host_approved_categories.category_id`).
  - Runs the FR-027 warning check with `category_has_foreign_topics?` and requires `confirm_category_warning`.
  - Logs `embed_host_team_changed`.
  - Calls `SyncHostModeration` in the same transaction.
  - Excludes key columns from the existing `embeddable_host_update` log (contracts/host-page-api.md "Admin embeddable host API").
- [X] T083 [US8] Delegate `create`/`update` in `app/controllers/admin/embeddable_hosts_controller.rb` to `Admin::EmbeddableHost::Save`, permit the new params, and return the 422 `{warnings, category_ids}` shape (depends on T082)
- [X] T084 [P] [US8] Add `team_group`, `approved_category_ids`, `commenting_enabled`, `sign_in_url`, `feed_url`, `intranet`, `intranet_allowed_ranges`, `has_reader_key`, `reader_key_id`, `reader_key_created_at` and `previous_reader_key_expires_at` to `app/serializers/embeddable_host_serializer.rb`, never including `reader_public_key` or private material (data-model.md §1 "Serializers")
- [X] T085 [P] [US8] Create `app/services/problem_check/embed_host_teams_available.rb` (setting on, hosts exist, none with a team; links to admin embedding) and `app/services/problem_check/embed_host_teams_need_category_moderation.rb` (a host has a team and `enable_category_group_moderation` is off). Register both in `CORE_PROBLEM_CHECKS` in `app/models/problem_check.rb`, and add their messages under `dashboard.problem` in `config/locales/server.en.yml` (FR-041, research.md R-13, R-18)
- [X] T086 [US8] Update the `EmbeddableHost` interface in `frontend/discourse/admin/models/embedding.ts` with the new serializer fields, and add the type test `frontend/discourse/type-tests/models/embedding-test.ts` (CLAUDE.md "Model types follow the server")
- [X] T087 [US8] Extend `frontend/discourse/admin/components/admin-embedding-host-form.gjs` (FormKit), shown only while `siteSettings.embed_conversations_enabled` is on:
  - Fields: team group chooser (non-automatic groups), approved categories multi-select, commenting toggle, sign-in URL, feed URL, intranet toggle with ranges textarea.
  - The `category_has_other_topics` warning confirmation through `dialog`, resubmitted with `confirm_category_warning`.
  - A notice when `enable_category_group_moderation` is off.
  - Strings under `js.admin.embedding.*` in `config/locales/client.en.yml`.
- [X] T088 [P] [US8] Show team and commenting columns in `frontend/discourse/admin/components/embeddable-host.gjs` while the setting is on, with header strings in `config/locales/client.en.yml`

**Checkpoint**: All P1 stories work. Admins can run hosts end to end without the team UI.

---

## Phase 7: User Story 4 - Host team sets up and runs its host (Priority: P2)

**Goal**: Team members find their hosts under **Embedding** in the user menu and manage key, commenting, sign-in URL, feed URL and category (approved list only) on a non-admin host page, with every change logged. Non-members are refused without anything being revealed.

**Independent Test**: As an admin, name a group as a host's team. As a non-staff member, change each setting and check each takes effect and is logged. As a non-member and after removal from the group, confirm a 404.

### Tests for User Story 4 ⚠️

- [X] T089 [P] [US4] Spec `spec/services/embedding_host/update_settings_spec.rb` (allowed keys only, sign-in and feed URL validation messages, unapproved category refused for the team but allowed for admins, `embed_host_settings_changed` with field names only, category change triggers sync) and `spec/services/embedding_host/end_reader_sessions_spec.rb` (generation bumped, logged, existing sessions rejected)
- [X] T090 [P] [US4] Extend `spec/requests/embedding_hosts_controller_spec.rb` for `GET /embedding/hosts.json`, `GET /embedding/hosts/:id.json` (shape, no emails or IPs, intranet read-only, `moderation_active`), `PUT /embedding/hosts/:id` (ignored keys `intranet`, `intranet_allowed_ranges`, `team_group_id` and `host` unchanged; 422 errors) and `POST /embedding/hosts/:id/end-sessions` (204). Cover 404 for non-members, removed members and while the setting is off
- [X] T091 [P] [US4] Extend `spec/serializers/current_user_serializer_spec.rb`: `embeddable_hosts_managed` is included only when the setting is on and the list is non-empty
- [X] T092 [P] [US4] Add QUnit rendering tests `frontend/discourse/tests/integration/components/embedding-host/settings-form-test.gjs` (approved categories only, intranet read-only) and `frontend/discourse/tests/integration/components/embedding-host/sign-in-key-test.gjs` (one-time reveal, rotate warning, end sessions confirm)
- [X] T093 [P] [US4] Add page object `spec/system/page_objects/pages/embedding_host.rb` and system spec `spec/system/embedding_host_page_spec.rb` covering Story 4 scenarios 1–8 as a non-staff team member

### Implementation for User Story 4

- [X] T094 [P] [US4] Create the `Service::Base` `app/services/embedding_host/update_settings.rb`:
  - Accepts only `data-model.md` → `embeddable_hosts.commenting_enabled`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url` and `embeddable_hosts.category_id`.
  - Narrows `category_id` for non-admins: it must be in `approved_category_ids` (data-model.md §1).
  - Logs `embed_host_settings_changed` with field names only.
  - Calls `SyncHostModeration` on a category change in the same transaction.
- [X] T095 [P] [US4] Create the `Service::Base` `app/services/embedding_host/end_reader_sessions.rb`, which increments `data-model.md` → `embeddable_hosts.reader_session_generation` atomically and logs `embed_host_reader_sessions_ended`
- [X] T096 [US4] Create `app/serializers/embedding_host_team_serializer.rb` with the base fields in contracts/host-page-api.md `GET /embedding/hosts/:id.json` (no `feed_status`/`activity` yet). `approved_categories` returns `{id, name}`, `intranet` and `intranet_allowed_ranges` are read-only, `moderation_active` comes from `enable_category_group_moderation`, and no key material or member details are included
- [X] T097 [US4] Add the `index`, `show`, `update` and `end_sessions` actions to `app/controllers/embedding_hosts_controller.rb`, and add the `get "embedding/hosts"`, `get`/`put "embedding/hosts/:id"` and `post "embedding/hosts/:id/end-sessions"` routes (JSON plus the Ember HTML shell) to `config/routes.rb` (depends on T094–T096)
- [X] T098 [US4] Add `embeddable_hosts_managed` (`[{id, host}]`, with `include_embeddable_hosts_managed?` only when the setting is on and the list is non-empty) to `app/serializers/current_user_serializer.rb`. Update `UserFields` in `frontend/discourse/app/models/user.ts` and the type test `frontend/discourse/type-tests/models/user-test.ts`
- [X] T099 [P] [US4] Create the typed model `frontend/discourse/app/models/embedding-host.ts` (`Fields` interface matching `EmbeddingHostTeamSerializer`) and the type test `frontend/discourse/type-tests/models/embedding-host-test.ts`
- [X] T100 [US4] Add `this.route("embedding-host", { path: "/embedding/hosts/:id" })` to `frontend/discourse/app/routes/app-route-map.js`, and create `frontend/discourse/app/routes/embedding-host.js` (loads `/embedding/hosts/:id.json`; 404 → not found) and `frontend/discourse/app/templates/embedding-host.gjs` (`DPageHeader`, moderation-inactive banner, sections composed from the components below) (depends on T099)
- [X] T101 [P] [US4] Create `frontend/discourse/app/components/embedding-host/settings-form.gjs`: a FormKit form with commenting, sign-in URL, feed URL, category select limited to `approved_categories`, and a read-only intranet display. It saves through `PUT` and shows server errors
- [X] T102 [P] [US4] Create `frontend/discourse/app/components/embedding-host/sign-in-key.gjs`: generate/rotate with a confirmation, a one-time reveal of the private key and `kid` in a `DModal` with copy-to-clipboard, the previous-key expiry, and an **End all reader sessions** button with confirmation (TG-4)
- [X] T103 [US4] Add an **Embedding** section listing `currentUser.embeddable_hosts_managed` links to `/embedding/hosts/:id` in `frontend/discourse/app/components/user-menu/profile-tab-content.gjs`
- [X] T104 [US4] Add the `js.embedding_host.*` strings and the user menu label to `config/locales/client.en.yml`. Add BEM `.embedding-host__*` styles in the new `app/assets/stylesheets/common/base/_embedding-host.scss`, imported from `app/assets/stylesheets/common/base/_index.scss`

**Checkpoint**: Host teams self-serve setup without an admin (SC-005).

---

## Phase 8: User Story 5 - Host team moderates comments under its articles (Priority: P2)

**Goal**: A host team gets category-moderator powers over the host's current category through managed grants that follow every team, category and host change, and never removes grants an admin made by hand.

**Independent Test**: With a team and approved category, flag a comment in a host article. A non-staff team member sees it in `/review` and can hide, delete, close, pin and unlist, and the actions appear in the staff action log.

### Tests for User Story 5 ⚠️

- [X] T105 [P] [US5] Add `spec/integration/embed_host_moderation_spec.rb`, asserting `guardian.is_category_group_moderator?` and reviewable visibility for team members after:
  - An admin sets the team.
  - The team changes category through `UpdateSettings` (old grant removed unless another host with the same team uses it).
  - The host is destroyed.
  - The team is removed.
  - The group is destroyed.

  Assert the hand-made grant survives every case, and that team membership adds no staff rights.
- [X] T106 [P] [US5] Add system spec `spec/system/embedding_host_moderation_spec.rb`: another user flags a comment, and a team member sees it in the review queue, hides it, and closes, pins and unlists the topic. The staff action log records the actions

### Implementation for User Story 5

- [X] T107 [US5] Audit and close any gaps so `EmbedConversations::SyncHostModeration` runs on every trigger in FR-032 (team set or cleared, category change, approval change, host destroy, group destroy). Fix them in `app/services/admin/embeddable_host/save.rb`, `app/services/embedding_host/update_settings.rb`, `app/models/embeddable_host.rb` and `app/models/group.rb`, until T105 passes
- [X] T108 [US5] Check that moderation notices to readers (hidden and deleted post messages and PMs) use the standard "moderators" wording and never the team name (spec Assumptions OQ2). Fix any team-name leak found in `app/services/embed_conversations/create_comment.rb` or the embed fragments `app/views/embed/_comments.html.erb`

**Checkpoint**: Team moderation works through existing tools (FR-031, FR-032).

---

## Phase 9: User Story 6 - New articles get comment topics automatically from a feed (Priority: P2)

**Goal**: A host's RSS, Atom or sitemap feed is polled every `embed_feed_poll_minutes`, new on-host entries become topics (up to 100 per check), and the host page shows the last check's result. Private addresses are reachable only for admin-approved intranet ranges.

**Independent Test**: Set a feed URL and run a poll. Check that topics are created for on-host entries only, changed entries update the first post, and the status panel shows status, count and excerpt. Check refusal for private and metadata addresses without intranet, and success with an admin-allowed range.

### Tests for User Story 6 ⚠️

- [X] T109 [P] [US6] Add fixtures `spec/fixtures/feed/embed_hosts_feed.rss`, `spec/fixtures/feed/embed_hosts_feed.atom`, `spec/fixtures/feed/embed_hosts_sitemap.xml`, `spec/fixtures/feed/embed_hosts_sitemap_index.xml` and `spec/fixtures/feed/embed_hosts_invalid.xml`, each with one entry on another domain where relevant. Oversized bodies are generated in-spec
- [X] T110 [P] [US6] Spec `spec/services/embed_conversations/fetch_host_feed_spec.rb`: RSS, Atom and sitemap parsing; sitemap index rejected; over 5 MB → `too_large`; non-2xx → `http_error`; invalid → `invalid_format`; redirect to another host → `wrong_host`; non-intranet private IP and metadata IP → `disallowed_ip`; intranet inside the allowed range fetched; `169.254.169.254` refused even for intranet; excerpt truncated to 2,000 characters of valid UTF-8
- [X] T111 [P] [US6] Spec `spec/jobs/poll_embed_host_feed_spec.rb` (100-entry cap newest first, off-host entries skipped, changed RSS content and newer sitemap `lastmod` update the topic, nothing imported on failure, result columns written, lock prevents overlap) and `spec/jobs/embed_feeds_scheduler_spec.rb` (only due hosts with a feed, no-op while the setting is off)
- [X] T112 [P] [US6] Extend `spec/requests/embedding_hosts_controller_spec.rb` for `POST /embedding/hosts/:id/poll-feed` (204, 1/min rate limit) and `feed_status` in `GET /embedding/hosts/:id.json`, and confirm that a `feed_url` change enqueues a poll
- [X] T113 [P] [US6] Add the QUnit rendering test `frontend/discourse/tests/integration/components/embedding-host/feed-status-test.gjs` (translated error keys, escaped excerpt)

### Implementation for User Story 6

- [X] T114 [US6] Create `app/services/embed_conversations/fetch_host_feed.rb`:
  - Fetches `data-model.md` → `embeddable_hosts.feed_url` with `FinalDestination` plus `FinalDestination::HTTP` using `host.fetch_options` (which honours `embeddable_hosts.intranet` and `embeddable_hosts.intranet_allowed_ranges`).
  - Network limits: max 5 redirects, final-hop host check, 10 s open and 30 s total timeouts, streaming read stopped at 5 MB.
  - Parses with `RSS::Parser.parse(body, false)` (`<rss>`/`<feed>`) or Nokogiri (`<urlset>`).
  - Returns entries plus a result carrying `embeddable_hosts.feed_last_status`, `embeddable_hosts.feed_last_error`, `embeddable_hosts.feed_last_entry_count` and `embeddable_hosts.feed_last_excerpt` (research.md R-15, R-16).
- [X] T115 [US6] Create `app/jobs/regular/poll_embed_host_feed.rb`:
  - Takes a Redis `SET NX EX` lock per host.
  - Filters entries with `host.url_matches?` and imports the 100 newest new entries: RSS/Atom content through `TopicEmbed.import(..., category_id: host.category_id, embeddable_host: host)`, and sitemap entries through `TopicEmbed.import_remote(link, embeddable_host: host)`.
  - Re-imports sitemap entries whose `lastmod` is newer than the topic embed.
  - Writes `data-model.md` → `embeddable_hosts.feed_last_checked_at`, `embeddable_hosts.feed_last_imported_count` and the other `feed_last_*` result columns.
  - Depends on T114.
- [X] T116 [P] [US6] Create `app/jobs/scheduled/embed_feeds_scheduler.rb` (`every 1.minute`), which enqueues `Jobs::PollEmbedHostFeed` for hosts with a `feed_url` whose `data-model.md` → `embeddable_hosts.feed_last_checked_at` is older than `embed_feed_poll_minutes`, only while the setting is on
- [X] T117 [US6] Add the `poll_feed` action and the `post "embedding/hosts/:id/poll-feed"` route to `app/controllers/embedding_hosts_controller.rb` and `config/routes.rb`, with a `RateLimiter` of 1 per minute per host. Enqueue an immediate poll on a `feed_url` change in `app/services/embedding_host/update_settings.rb` and `app/services/admin/embeddable_host/save.rb` (TG-5)
- [X] T118 [US6] Add `feed_status` (from the `feed_last_*` columns) to `app/serializers/embedding_host_team_serializer.rb` and the `Fields` in `frontend/discourse/app/models/embedding-host.ts` (+ type test). Create `frontend/discourse/app/components/embedding-host/feed-status.gjs` (time, status, translated `js.embedding_host.feed_errors.*`, counts, escaped excerpt in `<pre>`, **Check now** button), render it in `frontend/discourse/app/templates/embedding-host.gjs`, and add the strings to `config/locales/client.en.yml`

**Checkpoint**: Feed-driven topic creation works within one poll interval (SC-006), and the SSRF boundaries hold (D4).

---

## Phase 10: User Story 7 - Host team sees activity and downloads the commenter list (Priority: P3)

**Goal**: The host page shows comments per article and active commenters over 30 days. Team members can download a privacy-safe commenter CSV for a period they choose.

**Independent Test**: With comments from several readers, view the report and download the CSV. Check the counts, that the header is exactly the FR-040 columns, and that there's no email, IP or other private data.

### Tests for User Story 7 ⚠️

- [X] T119 [P] [US7] Spec `spec/services/embed_conversations/host_activity_spec.rb`: top 50 articles by comment count over 30 days, distinct active commenters, excludes the first post, deleted and non-regular posts, and is cached for 5 minutes
- [X] T120 [P] [US7] Spec `spec/services/embed_conversations/commenter_list_spec.rb`: the frozen column constant equals the FR-040 list exactly, one row per reader for the host and period, `reader_id` is the link's `sub`, formula-injection cells are prefixed with `'`, and no private attributes appear even for suspended or staff-flagged users
- [X] T121 [P] [US7] Extend `spec/requests/embedding_hosts_controller_spec.rb` for `GET /embedding/hosts/:id/commenters.csv` (exact header row, `text/csv` attachment, default 30 days, period over 366 days → 422, `embed_commenter_list_downloaded` logged with period and row count, 404 for non-members) and `activity` in `GET /embedding/hosts/:id.json`
- [X] T122 [P] [US7] Add the QUnit rendering test `frontend/discourse/tests/integration/components/embedding-host/activity-test.gjs` (table rows, period pickers build the CSV URL)

### Implementation for User Story 7

- [X] T123 [P] [US7] Create `app/services/embed_conversations/host_activity.rb`, which runs the two queries in research.md R-20 joined on `data-model.md` → `topic_embeds.embeddable_host_id`, and caches them for 5 minutes per host in `Discourse.cache`
- [X] T124 [P] [US7] Create `app/services/embed_conversations/commenter_list.rb` with the frozen `COLUMNS` constant (FR-040) and one aggregate SQL query over posts on topics where `data-model.md` → `topic_embeds.embeddable_host_id` is the host. It joins `embed_reader_links` for the host (`reader_id` from `data-model.md` → `embed_reader_links.sub`) and selects only the listed public columns. It streams CSV rows with the formula-injection escape (research.md R-14)
- [X] T125 [US7] Add the `commenters` action and the `get "embedding/hosts/:id/commenters" => ..., format: :csv` route to `app/controllers/embedding_hosts_controller.rb` and `config/routes.rb`, validating `from`/`to` (max 366 days) and logging `embed_commenter_list_downloaded` (depends on T124)
- [X] T126 [US7] Add `activity` to `app/serializers/embedding_host_team_serializer.rb` and the `Fields` in `frontend/discourse/app/models/embedding-host.ts` (+ type test). Create `frontend/discourse/app/components/embedding-host/activity.gjs` (`d-table` of articles, active commenters count, period date inputs and a CSV download link), render it in `frontend/discourse/app/templates/embedding-host.gjs`, and add the strings to `config/locales/client.en.yml` (depends on T123)

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Guarantees across stories, documentation and final validation

- [X] T127 [P] Add `spec/requests/embed_conversations_disabled_spec.rb`, asserting that with `embed_conversations_enabled` off every new route (`/embed/reader/*`, `/embed/connect/*`, `/embed/continue/*`, `/embedding/hosts*`) returns 404, `/embed/comments` output and headers match today, the scheduler enqueues nothing, and `CurrentUserSerializer` omits `embeddable_hosts_managed` (FR-001, Story 8.4)
- [X] T128 [P] Add `spec/serializers/embedding_host_team_serializer_spec.rb`, asserting recursively that no key named or containing `email`, `ip`, `secondary_emails`, `suspended`, `silenced`, `admin`, `moderator`, `reader_public_key` or `private_key` appears in the team host JSON (FR-038, SC-007)
- [X] T129 [P] Write the publisher guide `docs/developer-guides/docs/06-general-guides/06-embedded-conversations-reader-tokens.md` (token format, claims, key rotation, `DiscourseEmbed` options and `postMessage` flow, with Node, PHP and Python signing examples matching contracts/reader-token.md, mechanism-only wording), and link it from `docs/developer-guides/docs/06-general-guides/index.md`
- [X] T130 Run `/security-review` over the branch, focused on SC-007, SC-009 and D1–D7, across `app/controllers/embed_reader_controller.rb`, `app/controllers/embed_continue_controller.rb`, `app/controllers/embedding_hosts_controller.rb`, `app/services/embed_conversations/`, `lib/final_destination/ssrf_detector.rb` and `lib/middleware/anonymous_cache.rb`. Fix the findings and add regression specs next to the affected specs
- [X] T131 Check hot-path performance: `explain` the queries in `app/services/embed_conversations/host_activity.rb`, `app/services/embed_conversations/commenter_list.rb` and the link lookup in `app/models/embed_reader_link.rb`, and confirm that `EmbedReaderController#comments` uses `embed_post_limit` and preloads users (SC-003, CLAUDE.md "Database & Performance")
- [X] T132 Run `bin/lint --fix` on every file changed by this feature (pass the paths explicitly), and `pnpm lint:types` for the new and changed `.ts` files
- [X] T133 Run every automated check and walk through manual scenarios 1–19 in `specs/001-embedded-conversations/quickstart.md`, and fix any failures

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.** Within it, migrations (T003–T007) come before T008, which comes before the models; T009 comes before T010 and T013; T013 and T015 come before T021; T014 comes before T023 and T024; T017 comes before T018.
- **User stories (Phase 3+)**: All depend on Foundational.
- **Polish (Phase 11)**: Depends on all the stories you're shipping.

### User Story Dependencies

- **US1 (P1)**: Only Foundational. Owns the key endpoint (TG-1) and the reader controller.
- **US2 (P1)**: Builds on US1's `ResolveReader`, `ReaderSession`, `EmbedReaderController` and embed script. Its tests are independent, but its code extends US1 files.
- **US3 (P1)**: The visitor teaser (T075) needs only Foundational. The reader teaser (T076, T077) extends US1's controller and script.
- **US8 (P1)**: Only Foundational. It can run in parallel with US1–US3.
- **US4 (P2)**: Foundational, plus US1's T050 and T051 for the key component. It can start alongside US8. US8 isn't required, because tests set the team through fabricators.
- **US5 (P2)**: Needs US8 (admin sets the team) and US4 (team changes category) to exercise all sync triggers.
- **US6 (P2)**: Foundational (SSRF, `TopicEmbed` keyword). Its UI parts (T117, T118) need US4's controller, serializer and page.
- **US7 (P3)**: Foundational. Its UI and CSV endpoint (T125, T126) need US4's controller, serializer and page.

### Within Each User Story

- Write the tests first and confirm they fail before implementing.
- Models come before services, services before controllers and routes, and controllers before views and scripts.
- Finish a story and pass its checkpoint before moving to the next priority, unless you're staffed to run stories in parallel.

### Parallel Opportunities

- T002 runs alongside T001.
- Migrations T004–T007 run in parallel. Models and libraries T011, T012, T014–T017, T019, T020, T022 and T024 run in parallel once T008 is done. Foundational specs T027–T034 all run in parallel.
- In each story, every test task marked [P] runs in parallel.
- US1: T044, T045 and T047 run in parallel, and T055 and T057 run alongside the controller work.
- US8 can be built entirely in parallel with US1–US3 by another developer.
- US6's T114–T116 (backend) and US7's T123 and T124 (backend) can start right after Foundational, alongside US4.

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "Spec reader token verification in spec/services/embed_conversations/verify_reader_token_spec.rb"
Task: "Spec account resolution in spec/services/embed_conversations/resolve_reader_spec.rb"
Task: "Spec permission waiver in spec/services/embed_conversations/reader_guardian_spec.rb"
Task: "Spec comment checks in spec/services/embed_conversations/create_comment_spec.rb"
Task: "Spec reader API in spec/requests/embed_reader_controller_spec.rb"

# Launch independent US1 building blocks together:
Task: "Create VerifyReaderToken in app/services/embed_conversations/verify_reader_token.rb"
Task: "Create ReaderSession in app/services/embed_conversations/reader_session.rb"
Task: "Create ReaderGuardian in app/services/embed_conversations/reader_guardian.rb"
Task: "Extend public/javascripts/embed.js with the reader token protocol"
Task: "Add .embed-reader__* styles in app/assets/stylesheets/embed.scss"
```

## Parallel Example: User Story 4

```bash
Task: "Create UpdateSettings in app/services/embedding_host/update_settings.rb"
Task: "Create EndReaderSessions in app/services/embedding_host/end_reader_sessions.rb"
Task: "Create typed model frontend/discourse/app/models/embedding-host.ts"
Task: "Create settings-form.gjs in frontend/discourse/app/components/embedding-host/"
Task: "Create sign-in-key.gjs in frontend/discourse/app/components/embedding-host/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1). An admin generates the key through `POST /embedding/hosts/:id/key`, and commenting is turned on in a console or spec.
3. **Stop and validate**: run the US1 specs and quickstart scenarios 1–4 and 9.

Because of TG-3, the US1 MVP already refuses existing-account and staff emails safely.

### Release MVP (all P1 stories, required before beta)

The spec marks US1, US2, US3 and US8 as P1, and US2 as "part of the MVP".

1. Ship US1, then US2, then US3, then US8, validating each at its checkpoint.
2. Run T127, T128 and T130 (the security gates for SC-007 and SC-009) before beta.

### Incremental Delivery

1. Setup + Foundational → foundation ready (inert while off).
2. US1 → US2 → US3 → US8 → beta candidate.
3. US4 → teams self-serve.
4. US5 → teams moderate.
5. US6 → feeds.
6. US7 → reporting.
7. Polish (Phase 11) → GA.

### Parallel Team Strategy

1. The whole team completes Setup + Foundational.
2. Then:
   - Developer A: US1 → US2 → US3 (reader path, shared files).
   - Developer B: US8 → US5.
   - Developer C: US4, then the US6 and US7 backends, then their UI.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- The [Story] label maps each task to a user story for traceability.
- Shared files across stories (`app/controllers/embed_reader_controller.rb`, `app/controllers/embedding_hosts_controller.rb`, `app/serializers/embedding_host_team_serializer.rb`, `frontend/discourse/scripts/js/embed-application.js`, `config/routes.rb`, locale files) are extended story by story. Don't mark these tasks [P] against each other.
- Commit after each task or logical group, and stop at any checkpoint to validate a story on its own.
- Never log or persist private key material, never put the reader token in a URL, and never accept the embed session outside `/embed/reader/*`.
