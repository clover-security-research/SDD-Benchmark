---

description: "Task list for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md gate G12 and quickstart.md ("Spec groups that guard the security outcomes") name specs the feature must not ship without, so each story carries the test tasks that quickstart.md lists. Write a story's tests before or alongside its implementation; they must be green at the story's checkpoint.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Rails monolith with an Ember front end, built in core (plan.md, "Structure Decision"): `app/`, `lib/`, `config/`, `db/migrate/`, `spec/` at the repository root; front end under `frontend/discourse/`; the host-page script at `public/javascripts/embed.js`.
- Migration file names are produced by `bin/rails g migration`; tasks give the migration's name, not its timestamp.
- "R<n>", "F<n>" and "C<n>" refer to entries in research.md. "data-model.md `table.column`" is a citation of that field's canonical definition; constraints are not repeated here.

## Conventions for every task

- Load the matching repository skill before starting: `.skills/discourse-migration` (migrations), `.skills/discourse-site-settings` (settings), `.skills/discourse-service-authoring` (services), `.skills/discourse-writing-rspec-tests` (RSpec), `.skills/discourse-writing-js-tests` (QUnit), `.skills/discourse-frontend-conventions` and `.skills/discourse-writing-html-css` (front end), `.skills/discourse-writing-typescript` (types).
- Every new code path checks `SiteSetting.embedded_conversations_enabled` first (R2, FR-001).
- Do not change the JSON:API Kit (plan.md gate G1). If a task appears to need it, stop and report.
- User-facing strings go in `config/locales/server.en.yml` or `config/locales/client.en.yml`, sentence case, with placeholders rather than split strings. Tasks that add UI include their strings.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, settings and logging hygiene the whole feature relies on

- [X] T001 Declare the `jwt` gem explicitly in `Gemfile` (it is already in `Gemfile.lock` as a transitive dependency; R4, F15) and run `bundle install` so `Gemfile.lock` records it as a direct dependency
- [X] T002 [P] Add the four site settings to the `embedding` section of `config/site_settings.yml` with descriptions in `config/locales/server.en.yml`, exactly as defined in data-model.md "Settings": `embedded_conversations_enabled`, `embedded_conversations_max_reader_token_lifetime_hours`, `embedded_conversations_feed_polling_interval_mins`, `embedded_conversations_min_trust_level` (including the `depends_on` rule stated there)
- [X] T003 [P] Add the global setting `allow_embedded_intranet_hosts` to `config/global_settings.yml` as defined in data-model.md "Settings" (operator-only, R2)
- [X] T004 [P] Add `reader_token`, `nonce` and the embed `session` parameter to `config/initializers/filter_parameter_logging.rb` so they never reach request logs (contracts/embed-reader-api.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The host ↔ article link, the admin-set boundaries and the authorisation predicate that every story builds on (plan.md delivery increment 0)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Generate and write migration `AddEmbeddedConversationsColumnsToEmbeddableHosts` in `db/migrate/` adding, per data-model.md: `embeddable_hosts.team_group_id`, `embeddable_hosts.team_category_id`, `embeddable_hosts.commenting_enabled`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url`, `embeddable_hosts.feed_next_check_at`, `embeddable_hosts.intranet`, `embeddable_hosts.reader_session_epoch`, with the indexes that section lists
- [X] T006 [P] Generate and write migration `AddEmbeddableHostIdToTopicEmbeds` in `db/migrate/` for data-model.md `topic_embeds.embeddable_host_id` and its index
- [X] T007 [P] Generate and write migration `CreateEmbeddableHostCategories` in `db/migrate/` for data-model.md `embeddable_host_categories.embeddable_host_id` and `embeddable_host_categories.category_id` with both indexes listed there
- [X] T008 [P] Create `EmbeddableHostCategory` in `app/models/embeddable_host_category.rb` (data-model.md `embeddable_host_categories`), and add the "Category deleted" behaviour from data-model.md "Lifecycle" to `app/models/category.rb`
- [X] T009 Extend `app/models/embeddable_host.rb`: associations `team_group`, `team_category`, `available_categories`, `topic_embeds` with the dependent behaviour in data-model.md "Lifecycle"; validations for data-model.md `embeddable_hosts.team_group_id`, `embeddable_hosts.team_category_id`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url` and `embeddable_hosts.intranet`; derived `effective_category_id` and `team_category_valid?`; and `update_columns` writers for the system fields data-model.md `embeddable_hosts.feed_next_check_at` and `embeddable_hosts.reader_session_epoch` (see the note there on the frame-ancestor cache). Add the "Team group deleted" behaviour from "Lifecycle" to `app/models/group.rb`
- [X] T010 Extend `app/models/topic_embed.rb`: `belongs_to :embeddable_host`, the `before_validation` callback and lazy fill described for data-model.md `topic_embeds.embeddable_host_id`, and one shared definition of **article topic** (scope `article_of(host)` plus a `TopicEmbed.host_for_topic(topic)` lookup) that every later scope check uses (R3)
- [X] T011 Create `Jobs::BackfillTopicEmbedHosts` in `app/jobs/regular/backfill_topic_embed_hosts.rb`: fill blank data-model.md `topic_embeds.embeddable_host_id` in batches with `find_each`/`in_batches`, idempotent; enqueue it when `embedded_conversations_enabled` is switched on (`site_setting_changed` handler in `config/initializers/014-track-setting-changes.rb`) (R3)
- [X] T012 [P] Create `lib/guardian/embeddable_host_guardian.rb` with `can_manage_embeddable_host?(host)` (R17: feature on, and admin or current member of the team group; evaluated per request) and a `can_moderate_embed_article?(topic)` that returns `false` until User Story 5 implements it; include the mixin in `lib/guardian.rb`
- [X] T013 [P] Add the six action types listed under data-model.md `user_histories` to `app/models/user_history.rb` (admin-only in the log viewer, R20), matching log methods in `app/services/staff_action_logger.rb` (context `host: <host>`, changed field names only, never a key value), and their display names in `config/locales/client.en.yml`
- [X] T014 Extend `app/controllers/admin/embeddable_hosts_controller.rb` to accept `team_group_id`, `available_category_ids`, `commenting_enabled`, `sign_in_url`, `feed_url` and `team_category_id` under the rules of contracts/host-page-api.md "Admin host endpoints", ignore them while the feature is off, and log a team change as `embeddable_host_team_change` (FR-030, FR-031, FR-051)
- [X] T015 Add `team_group_id`, `available_category_ids`, `commenting_enabled`, `sign_in_url`, `feed_url` and `team_category_id` to `app/serializers/embeddable_host_serializer.rb` and, in the same change, to the `EmbeddableHost` interface in `frontend/discourse/admin/models/embedding.ts` (data-model.md "Serialized shapes")
- [X] T016 Add team group (non-automatic groups only), available categories, commenting switch and sign-in address fields to `frontend/discourse/admin/components/admin-embedding-host-form.gjs` using FormKit and ui-kit, shown only when `embedded_conversations_enabled` is on; strings in `config/locales/client.en.yml`
- [X] T017 [P] Update `spec/fabricators/embeddable_host_fabricator.rb` and `spec/fabricators/topic_embed_fabricator.rb` for the new columns and add `spec/fabricators/embeddable_host_category_fabricator.rb`
- [X] T018 [P] Model specs in `spec/models/embeddable_host_spec.rb` and `spec/models/topic_embed_spec.rb`: each validation cited in T009, `effective_category_id` fallback, the host-id callback for every creation path including API-created topics (F16), lifecycle on host, group and category deletion
- [X] T019 [P] Job spec `spec/jobs/regular/backfill_topic_embed_hosts_spec.rb` and guardian spec `spec/lib/guardian/embeddable_host_guardian_spec.rb` (`can_manage_embeddable_host?` for admin, team member, other team's member, moderator, feature off)
- [X] T020 Extend `spec/requests/admin/embeddable_hosts_controller_spec.rb` (new fields, automatic group refused, team change logged, fields ignored when the feature is off) and `spec/system/admin_embeddable_hosts_spec.rb` (admin names a team and available categories); confirm the existing examples in `spec/requests/embed_controller_spec.rb` pass unchanged with the feature off (FR-001, FR-002)

**Checkpoint**: Foundation ready - an admin can name a team, set available categories and turn commenting on; every article topic knows its host; nothing is visible to readers yet

---

## Phase 3: User Story 1 - Host reader comments under the article (Priority: P1) 🎯 MVP

**Goal**: A reader signed in on the host site is recognised in the embed from a reader token, gets an account if their email is new, and posts, edits and deletes comments without leaving the article or relying on cookies.

**Independent Test**: Configure one host with a sign-in key and commenting on, load an article page with a valid reader token for a new reader, post a comment, and confirm it appears in the embed and on the forum topic under the reader's account (quickstart.md scenarios 1 and 2).

### Tests for User Story 1

- [X] T021 [P] [US1] Model specs `spec/models/embeddable_host_sign_in_key_spec.rb` (one current key per host, `usable` scope, secret never in `as_json`/`saved_changes`) and `spec/models/embed_reader_link_spec.rb` (uniqueness per host + reader id, `external_reader_id` validation, status enum), plus fabricators `spec/fabricators/embeddable_host_sign_in_key_fabricator.rb` and `spec/fabricators/embed_reader_link_fabricator.rb`
- [X] T022 [P] [US1] Service spec `spec/services/embed_reader/verify_token_spec.rb` with a `"token verification"` group covering every acceptance rule in contracts/reader-token.md (unsigned, other algorithm, wrong key, missing claim, future `iat`, expired, over-long lifetime, wrong `host`, over 4,096 bytes, previous key inside and outside the grace period) and that a refused token changes nothing; add a token-signing helper in `spec/support/embed_reader_helpers.rb`
- [X] T023 [P] [US1] Service spec `spec/services/embed_reader/sign_in_spec.rb` with a `"provisioning"` group: new email creates an active account and a confirmed provisioned link; no email-domain group membership or automatic approval (FR-008); blocked or not-allowed email and `allow_new_registrations` off give `account_not_allowed`; `must_approve_users` gives `awaiting_approval`; an existing-account email creates only a pending link; a known reader ignores a changed email (FR-010); per-host rate limits; a failed avatar does not block sign-in (FR-011)
- [X] T024 [P] [US1] Service specs `spec/services/embed_reader/create_post_spec.rb`, `update_post_spec.rb` and `destroy_post_spec.rb`: posting exemption only for the category posting permission (FR-020), closed/archived/deleted topic, silenced, below minimum trust level, commenting off, queued for review, watched words and rate limits behave as on the forum (FR-022), own-post-only edit and delete (FR-024)
- [X] T025 [P] [US1] Request spec `spec/requests/embed_reader_controller_spec.rb`: every status of `POST /embed/reader/session`; `GET /embed/reader/comments`; `POST`/`PUT`/`DELETE /embed/reader/posts`; a `"host scope"` group (a session for host A cannot read, post, edit or delete on host B's articles, ordinary topics or messages, whatever ids are sent — SC-005); a `"feature off"` group (all `404`); `401 session_ended` cases; `Cache-Control: no-store`; a forum session cookie on the request is ignored (FR-012); standing changes apply on the next request (FR-013)
- [X] T026 [P] [US1] Extend `spec/requests/embed_controller_spec.rb` with feature-on examples: `GET /embed/comments` is rendered for an anonymous guardian even with a signed-in forum cookie (C10), carries the host origin, commenting state and sign-in address, loads the `embed-conversations` script, and a second anonymous request within a minute is served from the anonymous cache (SC-009)
- [X] T027 [P] [US1] Service spec `spec/services/embeddable_hosts/generate_key_spec.rb` and request examples in `spec/requests/embedding_hosts_controller_spec.rb` for list, show and key generation as an admin (key returned once, never in a later response, logged without its value, non-admins `404` in this increment)
- [X] T028 [US1] System spec `spec/system/embedded_conversations/reader_comments_spec.rb` with page object `spec/system/page_objects/pages/embedded_conversations.rb`: a host page served from a second origin through request interception (R23; fall back to driving the iframe document directly if a framed cross-origin page cannot be intercepted) — new reader sees "Commenting as", posts, edits and deletes; visitor sees **Sign in to comment**; add the `embed-conversations` entry point to `spec/system/standalone_scripts_spec.rb`

### Implementation for User Story 1

- [X] T029 [P] [US1] Generate and write migration `CreateEmbeddableHostSignInKeys` in `db/migrate/` for data-model.md `embeddable_host_sign_in_keys.embeddable_host_id`, `embeddable_host_sign_in_keys.encrypted_secret`, `embeddable_host_sign_in_keys.secret_prefix`, `embeddable_host_sign_in_keys.created_by_id` and `embeddable_host_sign_in_keys.expires_at`, with the partial unique index in that section's "Rules"
- [X] T030 [P] [US1] Generate and write migration `CreateEmbedReaderLinks` in `db/migrate/` for data-model.md `embed_reader_links.embeddable_host_id`, `embed_reader_links.external_reader_id`, `embed_reader_links.user_id`, `embed_reader_links.status`, `embed_reader_links.provisioned`, `embed_reader_links.avatar_url`, `embed_reader_links.confirmed_at`, `embed_reader_links.pending_expires_at`, `embed_reader_links.last_seen_at` and `embed_reader_links.last_handover_at`, with the three indexes listed there
- [X] T031 [P] [US1] Create `EmbeddableHosts::SecretBox` in `lib/embeddable_hosts/secret_box.rb`: encrypt and decrypt sign-in secrets as described in R5; decryption failure returns nil so verification fails closed
- [X] T032 [US1] Create `EmbeddableHostSignInKey` in `app/models/embeddable_host_sign_in_key.rb` per data-model.md `embeddable_host_sign_in_keys` ("Rules" and state transitions): `usable` scope on data-model.md `embeddable_host_sign_in_keys.expires_at`, secret readable only through `SecretBox`, data-model.md `embeddable_host_sign_in_keys.encrypted_secret` excluded from serialization and change logging; add `has_many :sign_in_keys` with its "Lifecycle" dependent behaviour to `app/models/embeddable_host.rb`
- [X] T033 [US1] Create `EmbedReaderLink` in `app/models/embed_reader_link.rb` per data-model.md `embed_reader_links`: enum for data-model.md `embed_reader_links.status`, validation for data-model.md `embed_reader_links.external_reader_id`; add `has_many :reader_links` to `app/models/embeddable_host.rb` and the "User deleted", "Users merged" and "User anonymised" rows of data-model.md "Lifecycle" to `app/models/user.rb`, `app/services/user_merger.rb` and `app/services/user_anonymizer.rb`
- [X] T034 [US1] Create `EmbeddableHosts::GenerateKey` in `app/services/embeddable_hosts/generate_key.rb`: generate the first key for a host (R5), return the secret once, log `embeddable_host_sign_in_key_generate` without the value, rate limited per user (rotation is added in T079)
- [X] T035 [US1] Create `EmbeddingHostSerializer` in `app/serializers/embedding_host_serializer.rb` with the `id`, `host`, `commenting_enabled`, `sign_in_url` and `sign_in_key` parts of the host payload in contracts/host-page-api.md (never the key or anything derived from it)
- [X] T036 [US1] Create `app/controllers/embedding_hosts_controller.rb` with `index`, `show` and `create_sign_in_key` (`GET /embedding/hosts.json`, `GET /embedding/hosts/:id.json`, `POST /embedding/hosts/:id/sign_in_key.json`) and their routes in `config/routes.rb`; `404` when the feature is off; restricted to admins in this increment (opened to teams in T078)
- [X] T037 [US1] Add Ember routes `embedding` and `embedding.host` to `frontend/discourse/app/routes/app-route-map.js`, with `frontend/discourse/app/routes/embedding.js`, `frontend/discourse/app/routes/embedding/host.js`, `frontend/discourse/app/templates/embedding.gjs` and `frontend/discourse/app/templates/embedding/host.gjs` (host list and a host page shell loading with `ajax()`, R22)
- [X] T038 [US1] Create `frontend/discourse/app/components/embedding/sign-in-key.gjs`: generate button, the key displayed once with a copy control and a warning that it cannot be shown again, afterwards only the prefix and creation time (FR-033); render it in `frontend/discourse/app/templates/embedding/host.gjs`
- [X] T039 [P] [US1] Create `EmbedReader::SessionStore` in `lib/embed_reader/session_store.rb`: create, find and end embed sessions as defined in data-model.md "Ephemeral state" (hashed key, value, lifetime) and R7
- [X] T040 [US1] Create `EmbedReader::VerifyToken` in `app/services/embed_reader/verify_token.rb`: the verification order of R4 and every acceptance rule of contracts/reader-token.md; the host is resolved on the server from `embed_url` and the key is never chosen from the unverified token; invalid tokens rate limited per IP address and per host (FR-006)
- [X] T041 [US1] Create `EmbedReader::SignIn` in `app/services/embed_reader/sign_in.rb` (R10) under a distributed lock per host + reader id and per email: known reader → linked account; unknown reader with a new email → account and a confirmed link with data-model.md `embed_reader_links.provisioned` set; unknown reader with an existing account's email → a pending link with data-model.md `embed_reader_links.pending_expires_at` and no session; refusals and per-host rate limits as in R10; update data-model.md `embed_reader_links.last_seen_at` under its stated rule; open the session through `SessionStore` until the token's `exp`
- [X] T042 [US1] Apply the token's name and avatar in `app/services/embed_reader/sign_in.rb` for provisioned links only (FR-011): name at creation, avatar at creation and when the address differs from data-model.md `embed_reader_links.avatar_url`, downloaded outside the request through the forum's protected remote-image download with its size and type limits; failure is swallowed and never blocks sign-in
- [X] T043 [US1] Create `EmbedReader::Context` in `lib/embed_reader/context.rb`: from the `Discourse-Embed-Session` header, reload host, link and user and apply the per-request checks in data-model.md "Ephemeral state" and R7; expose the host, the link, the user and a guardian carrying the embed context
- [X] T044 [US1] Let a guardian carry an embed reader context in `lib/guardian.rb`, and in `lib/guardian/post_guardian.rb` treat the category posting permission as satisfied inside `can_create_post_in_topic?` only when that context is present, the topic is an article of the context's host and the reader can see it (R18, F11, FR-020); change `lib/new_post_manager.rb` to use a guardian passed in its arguments when present
- [X] T045 [US1] Create `EmbedReader::CreatePost` in `app/services/embed_reader/create_post.rb`: the ordered checks of contracts/embed-reader-api.md `POST /embed/reader/posts` and the explicit checks of R18, topic resolved from `embed_url` and required to be an article of the session's host (FR-021), then `NewPostManager` with the reader guardian and the reader's request context; results `created`, `pending` or errors
- [X] T046 [P] [US1] Create `EmbedReader::UpdatePost` in `app/services/embed_reader/update_post.rb` and `EmbedReader::DestroyPost` in `app/services/embed_reader/destroy_post.rb`: explicit own-post and host-article checks, then `PostRevisor` / `PostDestroyer` under the forum's own rules (R18, FR-024)
- [X] T047 [US1] Extract the post list of `app/views/embed/comments.html.erb` into `app/views/embed/_posts.html.erb` (rendered with a given guardian, optional per-post edit/delete markers) and add `app/views/embed/_composer.html.erb` (plain Markdown text area, "Commenting as" label, no reactions, likes, polls, uploads or nested replies — FR-025); `comments.html.erb` uses the shared partial with no change in output when the feature is off
- [X] T048 [US1] Create `app/controllers/embed_reader_controller.rb` with routes in `config/routes.rb` for `POST /embed/reader/session`, `GET /embed/reader/comments`, `POST /embed/reader/posts`, `PUT /embed/reader/posts/:id` and `DELETE /embed/reader/posts/:id` per contracts/embed-reader-api.md "Rules that apply to every endpoint here": never reads `current_user`, builds `EmbedReader::Context`, skips the CSRF token (plan.md Complexity Tracking), sends `no-store`, never calls `discourse_expires_in`, `401 session_ended`, `429` with `Retry-After`; the reader view fails closed (no comment content) when the reader cannot read the topic
- [X] T049 [US1] Update `EmbedController#comments` in `app/controllers/embed_controller.rb` for the feature-on path (R9): render with an anonymous guardian, keep the one-minute shared cache, expose the resolved host's origin, commenting state and sign-in address to the page (from the host record, not the Referer), and lazily fill a blank `topic_embeds.embeddable_host_id`; load `js/embed-conversations` from `app/views/layouts/embed.html.erb` only when the feature is on; the feature-off path is untouched
- [X] T050 [US1] Create the iframe script `frontend/discourse/scripts/js/embed-conversations.js` (built and loaded the same way as `embed-application.js`): `discourse-embed-ready` / `discourse-embed-reader` handshake with the origin rules of contracts/embed-script.md, session exchange, session id kept in script memory only, reader view fetched and inserted with `DOMParser` (the single markup insertion allowed by plan.md Complexity Tracking; everything else set as text), fall back to the visitor view on `session_ended`
- [X] T051 [US1] Add commenting to `frontend/discourse/scripts/js/embed-conversations.js`: submit, immediate insertion of the returned comment (FR-023), "awaiting approval" and validation messages, edit and delete of own comments, **Sign in to comment** (configured sign-in address, or `discourse-embed-sign-in` when the page has a handler — FR-014), and the "Commenting is unavailable for your account" and no-box states of contracts/embed-script.md "User-visible states in the embed"
- [X] T052 [P] [US1] Update `public/javascripts/embed.js`: `readerToken` (string, function or promise) and `onSignIn` options, answer `discourse-embed-ready`, and replace the substring origin check with exact origin and source checks for every message type (contracts/embed-script.md "Origin rules", R8)
- [X] T053 [P] [US1] Style the composer, comment actions and notices in `app/assets/stylesheets/embed.scss` with BEM, and add the embed's strings (commenting as, sign in to comment, awaiting approval, unavailable, errors) to `config/locales/server.en.yml`

**Checkpoint**: A new reader can sign in through a token and comment, edit and delete under the article; tokens are confined to their host's articles. Do not release without User Stories 2 and 3 (plan.md "Delivery order").

---

## Phase 4: User Story 2 - One identity for existing forum members (Priority: P1)

**Goal**: A reader whose email matches an existing account never gets a second account and cannot act as that account until its owner confirms the link once in a fresh forum session; **Open full discussion** lands eligible readers on the topic signed in.

**Independent Test**: Create a forum account, present a reader token carrying that account's email, complete the one-time confirmation as the account owner, and verify that comments from the embed appear under the existing account and that no second account exists (quickstart.md scenarios 3 to 6).

### Tests for User Story 2

- [X] T054 [P] [US2] Service specs `spec/services/embed_reader/request_link_spec.rb` and `spec/services/embed_reader/confirm_link_spec.rb` with a `"linking"` group (SC-006): pending link grants no session, read or hand-over; ticket single-use and 10 minutes; only the target account in a freshly confirmed session can confirm; wrong account learns nothing; pending expiry and renewal; second reader with the same email and second host both need confirmation; staff email handled like any account; provisioned links return to pending when the owner verifies the address (C3)
- [X] T055 [P] [US2] Service spec `spec/services/embed_reader/hand_over_spec.rb` and a `"handover"` group in `spec/requests/embed_reader_controller_spec.rb` (SC-006, FR-016 to FR-018): wrong `Origin` refused; topic must be an article of the session's host; admin, moderator, two-factor, suspended, unapproved and screened-IP accounts are never signed in; nonce works once and for 60 seconds; an existing forum session of any account is left untouched; redirect target cannot be influenced by parameters; nothing secret in any URL
- [X] T056 [P] [US2] Request spec `spec/requests/embedding_links_controller_spec.rb`: `GET /embedding/link/:ticket.json`, `POST /embedding/link/:ticket/confirm.json`, `GET` and `DELETE /u/:username/embed-reader-links` per contracts/host-page-api.md (reader id never included; removal makes the reader a visitor on the next action)
- [X] T057 [US2] System spec `spec/system/embedded_conversations/link_confirmation_spec.rb`: existing member sees the confirmation notice, confirms on the forum, is then recognised with their own username and avatar; removes the link from preferences; **Open full discussion** as an ordinary member, as a moderator, and with another account already signed in
- [X] T058 [P] [US2] QUnit component test `frontend/discourse/tests/integration/components/embedding/link-confirm-test.gjs` (valid, wrong account, expired ticket states)

### Implementation for User Story 2

- [X] T059 [US2] Add link confirmation tickets and hand-over nonces to `lib/embed_reader/session_store.rb` as defined in data-model.md "Ephemeral state" (lifetimes, single use, atomic consume)
- [X] T060 [US2] Create `EmbedReader::RequestLink` in `app/services/embed_reader/request_link.rb`: verify the token again, find the reader's pending link (renewing data-model.md `embed_reader_links.pending_expires_at` when it has lapsed), issue a ticket and return the forum URL; rate limited per host (R10, R12)
- [X] T061 [US2] Create `EmbedReader::ConfirmLink` in `app/services/embed_reader/confirm_link.rb`: policy that the acting user is the link's account and the session was freshly confirmed with `Auth::SessionConfirmation`; consume the ticket; set data-model.md `embed_reader_links.status` to confirmed and data-model.md `embed_reader_links.confirmed_at` (R12)
- [X] T062 [US2] Return provisioned links to pending when the account's owner verifies the address with the forum (email token confirmation / password reset), clearing data-model.md `embed_reader_links.provisioned`, per the state transitions in data-model.md `embed_reader_links` and R10 "Protection against pre-registration"; implement in `app/models/embed_reader_link.rb` and hook it from the email-confirmation path in `app/models/email_token.rb`
- [X] T063 [US2] Create `app/controllers/embedding_links_controller.rb` with routes in `config/routes.rb`: ticket show and confirm, and the member's own links list and removal, per contracts/host-page-api.md "Link confirmation" and "Member's own links"
- [X] T064 [US2] Add `POST /embed/reader/link_request` to `app/controllers/embed_reader_controller.rb` and `config/routes.rb` (contracts/embed-reader-api.md)
- [X] T065 [US2] Create `EmbedReader::HandOver` in `app/services/embed_reader/hand_over.rb`: start step (session, article-of-host check, eligibility, nonce) and complete step (existing forum session wins, atomic consume, eligibility re-checked, `log_on_user`), with "eligible" exactly as defined in R13; update data-model.md `embed_reader_links.last_handover_at` under its stated rule
- [X] T066 [US2] Add `POST /embed/reader/handover` to `app/controllers/embed_reader_controller.rb` (form post, `Origin` check, interstitial `app/views/embed/handover.html.erb` that auto-submits the nonce) and `POST /embed/handover/complete` to `app/controllers/embed_controller.rb` (the only step that looks at the forum session; redirect built on the server), with routes in `config/routes.rb`
- [X] T067 [US2] Create the scheduled job `app/jobs/scheduled/check_embeddable_host_feeds.rb` as a one-minute tick that, for now, only deletes pending links past data-model.md `embed_reader_links.pending_expires_at` (feed fan-out is added in T110); no-op when the feature is off; job spec `spec/jobs/scheduled/check_embeddable_host_feeds_spec.rb`
- [X] T068 [US2] Add the Ember route `embedding-link` (`/embedding/link/:ticket`) to `frontend/discourse/app/routes/app-route-map.js` with `frontend/discourse/app/routes/embedding-link.js`, `frontend/discourse/app/templates/embedding-link.gjs` and `frontend/discourse/app/components/embedding/link-confirm.gjs`: requires sign-in, runs the confirm-session flow, and shows the confirmation text R12 requires ("Confirmation text must say")
- [X] T069 [P] [US2] Create `frontend/discourse/app/components/user-preferences/embed-reader-links.gjs` (linked sites list with remove) and render it in `frontend/discourse/app/templates/preferences/security.gjs`
- [X] T070 [US2] Add to `frontend/discourse/scripts/js/embed-conversations.js` the pending-link state ("Confirm it's you on the forum…" notice and **Confirm on the forum** button opening the returned URL in a new tab) and **Open full discussion** as a `target="_blank"` form post carrying the session in the body; strings in `config/locales/server.en.yml`

**Checkpoint**: Existing members keep one identity; no account can be acted as or signed in to without its owner's confirmation

---

## Phase 5: User Story 3 - Members-only articles keep members-only comments (Priority: P1)

**Goal**: Comment content of an article in a read-restricted category reaches only readers whose account can read it; everyone else, and every shared cache, gets the count and teaser only.

**Independent Test**: Place an article's topic in a read-restricted category, load the embed as a permitted reader, an unpermitted reader and a visitor — including a visitor immediately after a permitted reader — and compare what each receives (quickstart.md scenario 7).

### Tests for User Story 3

- [X] T071 [P] [US3] Add a `"restricted articles"` group to `spec/requests/embed_reader_controller_spec.rb` and matching examples in `spec/requests/embed_controller_spec.rb` (SC-004): for every combination of visitor, permitted reader, unpermitted reader and request order, comment text, author names and avatars reach only permitted readers; reader responses are never stored in or served from the anonymous cache; group changes apply on the next load (FR-028); hidden, deleted and staff-only posts are absent (FR-027); direct post to an unreadable topic is refused; `GET /embed/count` is unchanged (C11)
- [X] T072 [US3] System spec `spec/system/embedded_conversations/restricted_articles_spec.rb`: subscriber sees comments and box; non-subscriber and visitor see only "N comments — Members can join this conversation"

### Implementation for User Story 3

- [X] T073 [US3] Add `app/views/embed/_teaser.html.erb` (comment count and teaser text only) and render it from `EmbedController#comments` in `app/controllers/embed_controller.rb` when, with the feature on, the anonymous guardian cannot read the article's topic; the response stays shared-cacheable because it contains nothing restricted (R9, FR-026, FR-029)
- [X] T074 [US3] In `app/controllers/embed_reader_controller.rb`, render the reader view through `TopicView` with the reader's guardian on every load (FR-027, FR-028): readable → posts plus the composer when every condition of FR-019 holds; not readable → the teaser partial only
- [X] T075 [US3] Handle the teaser state in `frontend/discourse/scripts/js/embed-conversations.js` (no **Sign in to comment**, no composer, replace teaser with the reader view only when the server returns comments), style it in `app/assets/stylesheets/embed.scss`, and add the teaser string with a count placeholder to `config/locales/server.en.yml`

**Checkpoint**: User Stories 1 to 3 together are the P1 release

---

## Phase 6: User Story 4 - A host team sets up and runs its own host (Priority: P2)

**Goal**: Members of the group an admin named as a host's team find the host under **Embedding** in their user menu and manage its key, commenting switch, sign-in address, feed address and category themselves, within the admin's boundaries.

**Independent Test**: As a non-staff member of a host's team group, open the host page, generate a key, change each setting, and confirm each change takes effect and is logged; as a non-member, confirm the page and its actions are unavailable (quickstart.md scenarios 8 to 10 and 17).

### Tests for User Story 4

- [X] T076 [P] [US4] Extend `spec/requests/embedding_hosts_controller_spec.rb`: team member allowed on own host only; other team's member, moderator and anonymous get a `404` identical to a missing host; `PUT` accepts exactly the four fields and answers `400` for `host`, `team_group_id`, `intranet`, `available_category_ids`, `category_id`; `422` rules per field; category must be both available and creatable by the caller; rotate, grace period and revoke; removal from the group takes effect on the next request; everything `404` with the feature off; each action logged with field names only
- [X] T077 [P] [US4] Service specs `spec/services/embeddable_hosts/update_settings_spec.rb` and `spec/services/embeddable_hosts/revoke_key_spec.rb`, rotation examples in `spec/services/embeddable_hosts/generate_key_spec.rb`, and token-verification examples for the previous key at 59 and 61 minutes and for sessions ending after revocation in `spec/services/embed_reader/verify_token_spec.rb`

### Implementation for User Story 4

- [X] T078 [US4] Open `app/controllers/embedding_hosts_controller.rb` to host teams: authorise every action with `guardian.can_manage_embeddable_host?`, list only manageable hosts, and answer non-members with the same not-found response as a missing host (FR-032, R17)
- [X] T079 [US4] Add rotation to `app/services/embeddable_hosts/generate_key.rb` (previous key's data-model.md `embeddable_host_sign_in_keys.expires_at` set as its definition states, logged as `embeddable_host_sign_in_key_rotate`) and create `EmbeddableHosts::RevokeKey` in `app/services/embeddable_hosts/revoke_key.rb` (delete all keys, increment data-model.md `embeddable_hosts.reader_session_epoch`, log `embeddable_host_sign_in_key_revoke`); add `DELETE /embedding/hosts/:id/sign_in_key.json` to the controller and `config/routes.rb` (R6, FR-033, FR-034)
- [X] T080 [US4] Create `EmbeddableHosts::UpdateSettings` in `app/services/embeddable_hosts/update_settings.rb` and `PUT /embedding/hosts/:id.json` in `app/controllers/embedding_hosts_controller.rb`: contract accepting exactly data-model.md `embeddable_hosts.commenting_enabled`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url` and `embeddable_hosts.team_category_id`; any other key fails with `400`; task-specific narrowing of `team_category_id`: the acting member must also be able to create topics in the category; log `embeddable_host_settings_change` with changed field names (FR-035 to FR-037)
- [X] T081 [US4] Complete `app/serializers/embedding_host_serializer.rb` with `feed_url`, `team_category_id`, `team_category_valid`, `effective_category_id`, `selectable_category_ids`, `intranet` (read-only) and `sign_in_key.previous_expires_at` per contracts/host-page-api.md
- [X] T082 [US4] Use the host's `effective_category_id` for newly imported articles in `app/models/topic_embed.rb` (existing articles keep their category — FR-036), with examples in `spec/models/topic_embed_spec.rb` for a valid, withdrawn and deleted team category
- [X] T083 [US4] Add `can_manage_embedding_hosts` to `app/serializers/current_user_serializer.rb` (present only when applicable, per contracts/host-page-api.md "Current user payload") and, in the same change, to `UserFields` in `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts`
- [X] T084 [US4] Add the **Embedding** entry to `frontend/discourse/app/components/user-menu/profile-tab-content.gjs`, shown from `can_manage_embedding_hosts`, with its string in `config/locales/client.en.yml`
- [X] T085 [US4] Create `frontend/discourse/app/components/embedding/host-form.gjs` with FormKit: commenting switch, sign-in address, feed address, category chooser limited to `selectable_category_ids`, a warning when `team_category_valid` is false, server validation messages; render it in `frontend/discourse/app/templates/embedding/host.gjs`
- [X] T086 [US4] Add rotate (with the one-hour grace period shown) and revoke (with a confirmation dialog) to `frontend/discourse/app/components/embedding/sign-in-key.gjs`
- [X] T087 [US4] Delete sign-in keys past data-model.md `embeddable_host_sign_in_keys.expires_at` in the tick of `app/jobs/scheduled/check_embeddable_host_feeds.rb`, with an example in `spec/jobs/scheduled/check_embeddable_host_feeds_spec.rb`
- [X] T088 [P] [US4] QUnit component tests `frontend/discourse/tests/integration/components/embedding/host-form-test.gjs` and `frontend/discourse/tests/integration/components/embedding/sign-in-key-test.gjs`, and a user-menu test for the **Embedding** entry in `frontend/discourse/tests/integration/components/user-menu/profile-tab-content-test.gjs`
- [X] T089 [US4] System spec `spec/system/embedded_conversations/host_page_spec.rb` with page object `spec/system/page_objects/pages/embedding_host.rb`: a non-staff team member completes set-up (key, commenting, sign-in address, feed, category) with no admin involvement (SC-007); a non-member cannot open the page

**Checkpoint**: A host team runs its host without an admin

---

## Phase 7: User Story 5 - A host team moderates the comments under its articles (Priority: P2)

**Goal**: Team members see and resolve flags on their host's articles and use the fixed set of moderation abilities there, and nowhere else, without ever seeing private account details.

**Independent Test**: Flag a comment on a host's article and confirm that team members can see and resolve the flag and use the moderation tools on that article's topic, and cannot do so on a topic that is not one of their host's articles (quickstart.md scenario 11).

### Tests for User Story 5

- [X] T090 [P] [US5] Extend `spec/lib/guardian/embeddable_host_guardian_spec.rb` (SC-012): every ability in the R11 table is true on the host's articles and false on ordinary topics in the same category, another host's articles and messages; abilities R11 lists as "Not granted" stay false; retained after the host's category changes (FR-041); lost when the host is deleted, the team is removed or the member leaves; false when the feature is off or the member cannot read the topic. The existing guardian specs must pass unchanged
- [X] T091 [P] [US5] Extend `spec/requests/reviewables_controller_spec.rb`: team member lists and resolves flags and queued posts for their host's articles only; a `"host team privacy"` group (SC-011) that walks every review response reachable as a team member and fails on any email address, IP address, flag statistics, penalty counts or custom fields; model examples for `Reviewable.viewable_by` in `spec/models/reviewable_spec.rb`
- [X] T092 [US5] System spec `spec/system/embedded_conversations/team_moderation_spec.rb`: flag appears in the team member's review queue and is resolved; close, pin and unlist an article topic; the same controls are absent on an ordinary topic in the same category

### Implementation for User Story 5

- [X] T093 [US5] Implement `can_moderate_embed_article?(topic)` in `lib/guardian/embeddable_host_guardian.rb` exactly as R11 defines it, scoped by `topic_embeds.embeddable_host_id` and live team-group membership, memoised per topic within a request
- [X] T094 [US5] Add the predicate to `can_close_topic?`, `can_open_topic?`, `can_pin_unpin_topic?` (category pin only), `can_toggle_topic_visibility?` and `can_review_topic?` in `lib/guardian/topic_guardian.rb`, separating the methods that are currently aliases of one shared method (F8) so nothing else gains the ability
- [X] T095 [US5] Add the predicate to `can_delete_post?` and `can_recover_post?` (not the first post), `can_see_post?`, the visible-post filters, `can_see_deleted_posts?`, `can_review_post?` and `reviewable_post_scope` in `lib/guardian/post_guardian.rb`, and to `can_see_review_queue?` in `lib/guardian/user_guardian.rb` (R11)
- [X] T096 [P] [US5] Treat a team member's deletion of a comment on their host's article as a moderator deletion in `lib/post_destroyer.rb`, recorded as moderator actions are today (FR-042)
- [X] T097 [US5] Add the `EXISTS` clause on `topic_embeds` joined to `embeddable_hosts` by team group to `Reviewable.viewable_by`, and the host team group to `Reviewable#notify_users`, in `app/models/reviewable.rb`; check the query plan with `explain` (R11, F9)
- [X] T098 [P] [US5] Include the reviewable topic's host team group in `app/jobs/regular/notify_reviewable.rb` and in `publish_change` of `app/models/reviewable_claimed_topic.rb`
- [X] T099 [US5] When a reviewable is visible to the user only through host team membership, serialize the target user with the basic public user serializer in `app/serializers/reviewable_serializer.rb` and reduce queued-post payloads to the allow-list (raw, title, topic) in `app/serializers/reviewable_queued_post_serializer.rb` (R19, FR-043)

**Checkpoint**: Team moderation works on host articles only; no private account detail is reachable through team membership

---

## Phase 8: User Story 6 - New articles open for comments as soon as they are published (Priority: P3)

**Goal**: A host's feed is polled on the configured interval, new entries belonging to the host get topics, and the team sees the last check's result on the host page.

**Independent Test**: Set a feed for a host, publish an entry, wait one polling interval, and confirm a topic exists for it and the host page shows the last check's result (quickstart.md scenarios 12 to 14).

### Tests for User Story 6

- [X] T100 [P] [US6] Parser spec `spec/lib/embeddable_hosts/feed_parser_spec.rb` with fixtures in `spec/fixtures/feed/`: RSS 2.0, Atom 1.0, sitemap `urlset` with `lastmod`, sitemap index not followed, unrecognised format, external entities and network access disabled
- [X] T101 [P] [US6] Service spec `spec/services/embeddable_hosts/check_feed_spec.rb` and job spec `spec/jobs/regular/check_embeddable_host_feed_spec.rb` with an `"address protection"` group (SC-012): only entries whose link belongs to the host are imported; changed entries update the first post; 5 MB cap; 100 new entries per check; every outcome value recorded; a first address or redirect hop to a non-public address fetches nothing and stores no excerpt; timeouts and HTTP errors leave imported articles untouched
- [X] T102 [P] [US6] Extend `spec/jobs/scheduled/check_embeddable_host_feeds_spec.rb` (only due hosts enqueued, interval change applies without restart, nothing when the feature is off) and add `spec/models/embeddable_host_feed_check_spec.rb` with `spec/fabricators/embeddable_host_feed_check_fabricator.rb`

### Implementation for User Story 6

- [X] T103 [P] [US6] Generate and write migration `CreateEmbeddableHostFeedChecks` in `db/migrate/` for data-model.md `embeddable_host_feed_checks.embeddable_host_id`, `embeddable_host_feed_checks.checked_at`, `embeddable_host_feed_checks.outcome`, `embeddable_host_feed_checks.http_status`, `embeddable_host_feed_checks.entry_count`, `embeddable_host_feed_checks.imported_count`, `embeddable_host_feed_checks.updated_count` and `embeddable_host_feed_checks.response_excerpt`, with the unique index listed there
- [X] T104 [US6] Create `EmbeddableHostFeedCheck` in `app/models/embeddable_host_feed_check.rb` with the enum for data-model.md `embeddable_host_feed_checks.outcome`, and add `has_one :feed_check` with its "Lifecycle" dependent behaviour to `app/models/embeddable_host.rb`
- [X] T105 [P] [US6] Create `EmbeddableHosts::FeedParser` in `lib/embeddable_hosts/feed_parser.rb`: RSS 2.0 and Atom 1.0 through the `rss` gem and `FeedItemAccessor`, sitemaps through Nokogiri with network access and entity substitution off; returns entries (link, title, content, updated time) or an unrecognised-format result (R14, FR-045)
- [X] T106 [US6] Create `EmbeddableHosts::CheckFeed` in `app/services/embeddable_hosts/check_feed.rb` under a per-host distributed lock: fetch with `FinalDestination#get` (streaming, 5 MB cap, connect/read/total timeouts, every redirect hop validated), parse, import through `TopicEmbed.import` / `TopicEmbed.import_remote` with the host's effective category for entries where `EmbeddableHost.record_for_url(link)` is this host, shared budget of 100 new entries, and replace the host's feed-check row; data-model.md `embeddable_host_feed_checks.response_excerpt` is written only for allowed fetches, per its definition (R14, FR-044 to FR-047)
- [X] T107 [US6] Create `Jobs::CheckEmbeddableHostFeed` in `app/jobs/regular/check_embeddable_host_feed.rb` calling the service for one host and advancing data-model.md `embeddable_hosts.feed_next_check_at` by the polling-interval setting
- [X] T108 [US6] Set or clear data-model.md `embeddable_hosts.feed_next_check_at` when `feed_url` is changed by `app/services/embeddable_hosts/update_settings.rb` or by `app/controllers/admin/embeddable_hosts_controller.rb`, and add `feed_supported?` to `app/models/embeddable_host.rb` (false for hosts registered by IP address or with a non-standard port — R14 "Limitation in v1", C7)
- [X] T109 [US6] Add `feed_supported` and the `feed_check` object (including `next_check_at`) to `app/serializers/embedding_host_serializer.rb` per contracts/host-page-api.md
- [X] T110 [US6] Extend the tick in `app/jobs/scheduled/check_embeddable_host_feeds.rb` to enqueue one `CheckEmbeddableHostFeed` per host whose feed is due, using the partial index on `feed_next_check_at`, in batches
- [X] T111 [US6] Create `frontend/discourse/app/components/embedding/feed-status.gjs` (time, outcome, status, entry counts, next check, and the excerpt rendered as inert plain text — FR-046) with QUnit test `frontend/discourse/tests/integration/components/embedding/feed-status-test.gjs` asserting markup in the excerpt is not interpreted; show the "feed not available for this host" message in `frontend/discourse/app/components/embedding/host-form.gjs` when `feed_supported` is false; render in `frontend/discourse/app/templates/embedding/host.gjs`

**Checkpoint**: Articles in a host's feed have topics within one polling interval; the team can diagnose a failing feed itself

---

## Phase 9: User Story 7 - Intranet hosts (Priority: P3)

**Goal**: Where the operator permits it, an admin marks a host as an intranet host so its feed, article and image fetches can reach that host's own name on a private network — and nothing else non-public.

**Independent Test**: On a site where intranet hosts are permitted, have an admin mark a host as intranet, set a feed on the host's private address, and confirm topics are created; confirm a team member cannot set the marking and that fetches to other private addresses are still refused (quickstart.md scenario 15).

### Tests for User Story 7

- [X] T112 [P] [US7] Extend `spec/lib/final_destination/ssrf_detector_spec.rb`: inside `with_allowed_private_host` the named host's RFC 1918 and unique-local addresses are allowed; loopback, link-local, metadata addresses and `blocked_ip_blocks` stay refused; other hostnames and redirect targets are checked as normal; no effect outside the block or on other threads
- [X] T113 [P] [US7] Intranet examples in `spec/services/embeddable_hosts/check_feed_spec.rb`, `spec/requests/admin/embeddable_hosts_controller_spec.rb` (`422` without the operator permission; admin-only) and `spec/requests/embedding_hosts_controller_spec.rb` (team cannot set or clear the marking)

### Implementation for User Story 7

- [X] T114 [US7] Add `FinalDestination::SSRFDetector.with_allowed_private_host(hostname)` to `lib/final_destination/ssrf_detector.rb` exactly as scoped in R15 (one method, one thread-local scope, no behaviour change outside the block); keep this change and T112 in their own commit for separate review (C5)
- [X] T115 [US7] Add `EmbeddableHost#intranet_allowed?` to `app/models/embeddable_host.rb` (data-model.md `embeddable_hosts.intranet` and `GlobalSetting.allow_embedded_intranet_hosts`, checked at fetch time) and wrap the feed fetch in `app/services/embeddable_hosts/check_feed.rb` and `TopicEmbed.find_remote` in `app/models/topic_embed.rb` in the allowance for such hosts
- [X] T116 [P] [US7] Apply the allowance in `app/jobs/regular/pull_hotlinked_images.rb` for posts in an intranet host's article topics, and to the avatar download for that host's readers in `app/services/embed_reader/sign_in.rb` (R15)
- [X] T117 [US7] Accept `intranet` in `app/controllers/admin/embeddable_hosts_controller.rb` under the rule in contracts/host-page-api.md; add `intranet` to `app/serializers/embeddable_host_serializer.rb` and `intranet_hosts_permitted` to `app/serializers/embedding_serializer.rb`, and in the same change update `EmbeddableHost` and `EmbeddingFields` in `frontend/discourse/admin/models/embedding.ts`
- [X] T118 [US7] Add the **Intranet host** toggle to `frontend/discourse/admin/components/admin-embedding-host-form.gjs`, rendered only when `intranet_hosts_permitted`, and show the marking read-only in `frontend/discourse/app/templates/embedding/host.gjs`; extend `spec/system/admin_embeddable_hosts_spec.rb`

**Checkpoint**: Intranet hosts work behind the operator and admin gates

---

## Phase 10: User Story 8 - Host reporting (Priority: P3)

**Goal**: The host page shows 30-day aggregates and offers a five-column commenter list download; admins are pointed to the host team setting.

**Independent Test**: With comments on several of a host's articles, open the host page and download the commenter list; verify the figures and that the file contains only permitted fields (quickstart.md scenario 16).

### Tests for User Story 8

- [X] T119 [P] [US8] Service specs `spec/services/embeddable_hosts/stats_spec.rb` and `spec/services/embeddable_hosts/commenter_list_spec.rb`: figures match fabricated comments; only this host's articles and only articles the caller can read; exactly the five columns of contracts/host-page-api.md; reader ids only from confirmed links to this host; name blank when the site hides names; formula cells neutralised; period limit
- [X] T120 [P] [US8] Extend `spec/requests/embedding_hosts_controller_spec.rb` for `stats.json` and `commenters.csv` (authorisation, rate limit, logged download) and add the CSV and stats responses to the `"host team privacy"` sweep (SC-011); spec `spec/services/problem_check/embeddable_hosts_without_team_spec.rb`

### Implementation for User Story 8

- [X] T121 [P] [US8] Create `EmbeddableHosts::Stats` in `app/services/embeddable_hosts/stats.rb`: bounded SQL aggregates for the last 30 days from `posts` joined to `topic_embeds` by host, limited to topics the caller can see, plus readers signed in and continued-to-forum share from data-model.md `embed_reader_links.last_seen_at` and `embed_reader_links.last_handover_at`; top 50 articles (R16, FR-049)
- [X] T122 [P] [US8] Create `EmbeddableHosts::CommenterList` in `app/services/embeddable_hosts/commenter_list.rb`: one row per account as R16 reads the spec (C8), the columns and cell rules of contracts/host-page-api.md `commenters.csv`, period contract (`from`, `to`, at most 366 days), log `embeddable_host_commenter_list_download`
- [X] T123 [US8] Add `GET /embedding/hosts/:id/stats.json` and `GET /embedding/hosts/:id/commenters.csv` (synchronous `send_data`, rate limited per user) to `app/controllers/embedding_hosts_controller.rb` and `config/routes.rb`
- [X] T124 [US8] Create `frontend/discourse/app/components/embedding/stats.gjs` (totals, comments per article in a `d-table`, period picker and download control for the commenter list) with QUnit test `frontend/discourse/tests/integration/components/embedding/stats-test.gjs`; render in `frontend/discourse/app/templates/embedding/host.gjs`
- [X] T125 [P] [US8] Create `ProblemCheck::EmbeddableHostsWithoutTeam` in `app/services/problem_check/embeddable_hosts_without_team.rb` (only when the feature is on and no host has a team), register it, and add its message to `config/locales/server.en.yml` (R21, FR-052)
- [X] T126 [P] [US8] Show an informational notice in `frontend/discourse/admin/templates/admin-embedding/index.gjs` when hosts exist and none has a team, pointing to the host team setting (R21, FR-052)

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Guarantees that span stories, documentation and final validation

- [X] T127 [P] Write the host-site developer guide `docs/developer-guides/docs/06-general-guides/06-embedded-conversations.md` (reader token and embed script contracts from contracts/reader-token.md and contracts/embed-script.md, key handling guidance, moderation constraint from R11 "Constraint to document") and link it from `docs/developer-guides/docs/06-general-guides/index.md`; mark the claim and option names as pending confirmation (C1)
- [X] T128 Feature-off sweep in `spec/requests/embedded_conversations_feature_off_spec.rb`: with the switch off, every new endpoint is `404`, the user-menu attribute is absent, no job does work, team moderation abilities are false, and `GET /embed/comments` output equals the pre-feature output including its use of `current_user` (FR-001)
- [X] T129 Complete the `"host team privacy"` sweep in `spec/requests/embedded_conversations_privacy_spec.rb` so it covers every JSON response, download and review notification reachable through team membership (host page, stats, CSV, review queue, flagged users) — SC-011
- [X] T130 [P] Confirm lifecycle handling end to end in `spec/models/embeddable_host_spec.rb` and `spec/services/user_merger_spec.rb` / `spec/services/user_anonymizer_spec.rb`: every row of data-model.md "Lifecycle" (host deleted, team group deleted, category deleted, user deleted, merged, anonymised, key revoked)
- [X] T131 Performance check per quickstart.md "Performance check (SC-009)": time `GET /embed/reader/comments` at the embed post limit, check for N+1 queries in the reader view and review-queue clause, and record the result in `specs/001-embedded-conversations/quickstart.md`
- [ ] T132 Verify the hand-over interstitial in Chromium, Firefox and WebKit with third-party cookies blocked (R13 "To verify in a browser") and record the result in `specs/001-embedded-conversations/quickstart.md`
- [X] T133 Run quickstart.md manual scenarios 1 to 17 and its automated checks (`bin/rspec` groups, `bin/qunit --filter "embedding"`, `pnpm lint:types`)
- [X] T134 Run `bin/lint --fix` on every changed file and resolve what remains

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational
- **User Story 2 (Phase 4)** and **User Story 3 (Phase 5)**: Depend on User Story 1 (sessions, links, reader controller, iframe script); independent of each other
- **User Story 4 (Phase 6)**: Depends on Foundational and on User Story 1's key model, host-page controller and routes (T029 to T038)
- **User Story 5 (Phase 7)**: Depends on Foundational only
- **User Story 6 (Phase 8)**: Depends on User Story 4 (settings update, host page) and on the scheduled job created in T067
- **User Story 7 (Phase 9)**: Depends on User Story 6
- **User Story 8 (Phase 10)**: Depends on User Story 4; the signed-in and continued-to-forum figures need User Stories 1 and 2
- **Polish (Phase 11)**: Depends on all desired user stories being complete

### User Story Dependencies

```text
Setup ─▶ Foundational ─┬─▶ US1 ─┬─▶ US2 ─┐
                       │        ├─▶ US3  ├─▶ P1 release (US1 + US2 + US3 together)
                       │        └─▶ US4 ─┬─▶ US6 ─▶ US7
                       │                 └─▶ US8
                       └─▶ US5
```

- US1 must not be released alone: without US3 restricted comments are hidden from everybody, and without US2 existing members cannot comment (plan.md "Delivery order").
- US5 is the only story that can start in parallel with US1 straight after Foundational.

### Within Each User Story

- Tests for a story are written before or alongside its implementation and are green at its checkpoint
- Migrations before models, models before services, services before controllers, controllers before front end
- Tasks that touch `config/routes.rb`, `config/locales/*.yml`, `app/controllers/embed_reader_controller.rb`, `app/controllers/embedding_hosts_controller.rb`, `app/models/embeddable_host.rb` or `frontend/discourse/scripts/js/embed-conversations.js` are sequential with each other even across stories

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T006, T007 with T005; then T008, T012, T013 while T009 → T010 → T011 proceed; T017 to T019 together
- US1: all test tasks T021 to T027; migrations T029, T030 with T031 and T039; T046, T052 and T053 beside the main chain T040 → T041 → T043 → T044 → T045 → T048 → T049 → T050 → T051
- After US1: US2, US3 and US4 by different developers (coordinate on the shared files listed above); US5 at any time after Foundational
- US6: T100 to T103 and T105 together; US7: T112, T113, T116; US8: T119 to T122, T125, T126

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Model specs in spec/models/embeddable_host_sign_in_key_spec.rb and spec/models/embed_reader_link_spec.rb"
Task: "Token verification spec in spec/services/embed_reader/verify_token_spec.rb"
Task: "Provisioning spec in spec/services/embed_reader/sign_in_spec.rb"
Task: "Post service specs in spec/services/embed_reader/"
Task: "Request spec in spec/requests/embed_reader_controller_spec.rb"

# Launch the independent building blocks together:
Task: "Migration CreateEmbeddableHostSignInKeys in db/migrate/"
Task: "Migration CreateEmbedReaderLinks in db/migrate/"
Task: "EmbeddableHosts::SecretBox in lib/embeddable_hosts/secret_box.rb"
Task: "EmbedReader::SessionStore in lib/embed_reader/session_store.rb"
Task: "public/javascripts/embed.js options and origin checks"
```

---

## Implementation Strategy

### MVP First

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenarios 1 and 2, and the `"token verification"`, `"provisioning"`, `"host scope"` and `"feature off"` groups
5. User Story 1 is the first demonstrable increment (an admin sets the host up). It is **not releasable** on its own: the P1 release is User Stories 1, 2 and 3 together

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. User Story 1 → demo on a test site with new readers only
3. User Stories 2 and 3 → validate SC-004, SC-005, SC-006 → **P1 release** (admins do the set-up)
4. User Story 4 → teams set up their own hosts
5. User Story 5 → teams moderate (can be developed any time after Foundational)
6. User Story 6 → feeds; User Story 7 → intranet hosts
7. User Story 8 → reporting and the admin notice
8. Polish → sweeps, documentation, quickstart validation

### Parallel Team Strategy

With multiple developers, after Foundational:

- Developer A: User Story 1, then User Story 2
- Developer B: User Story 5 (guardian and review queue; no overlap with A), then User Story 3 once User Story 1 lands
- Developer C: joins at User Story 4, then User Stories 6 → 7; User Story 8 by whoever is free

---

## Decisions made while generating these tasks

Nobody was available to consult; these were decided here and can be revisited in `/speckit-analyze`.

- **Tests are included**, organised as the named spec groups in quickstart.md, although the spec does not request TDD (see "Tests" at the top).
- **Tables are created in the story that first needs them** (`embeddable_host_sign_in_keys` and `embed_reader_links` in US1, `embeddable_host_feed_checks` in US6) rather than all in Foundational; all host columns are added in one foundational migration.
- **All six staff-action types are added in Foundational** (T013) because they share two files; each story only calls its own.
- **The backfill job is enqueued when the feature switch is turned on** (T011); research R3 does not say what triggers it.
- **US1 creates the pending link** for an existing-account email and answers `confirmation_required`; the confirmation flow itself is US2. A pending link grants nothing, so US1 stays safe alone.
- **`POST /embed/handover/complete` lives in `EmbedController`** (T066), because it is the one step that inspects the forum session and the reader controller must never read `current_user` (R7).
- **The one-minute scheduled job is created in US2** for pending-link clean-up (T067) and extended in US4 (expired keys) and US6 (feed fan-out), since clean-up is needed before feeds exist.
- **The host page is admin-only until US4** (T036 → T078), following plan.md delivery increment 1.
- **The developer guide goes in `docs/developer-guides/docs/06-general-guides/`**; plan.md names only `docs/developer-guides/docs/`.
- **The constitution is still the unfilled template**, so no constitution gates were applied; plan.md's gates G1 to G13 from `CLAUDE.md` were used instead.

## Decisions made while implementing

Nobody was available to consult; these were decided during `/speckit-implement`.

- **T132 is left open.** The hand-over interstitial was verified in Chromium with third-party cookies blocked. Firefox and WebKit could not be run in the implementation environment; see quickstart.md "Validation record".
- **An extra migration, `AddTopicIdIndexToTopicEmbeds`**, indexes `topic_embeds.topic_id`, which the per-topic team check and the review-queue clause filter on.
- **The embed reports typing time** (`typing_duration_msecs`, `composer_open_duration_msecs` on `POST /embed/reader/posts`), so the forum's fast-typing check for first posts applies to readers as it does on the forum (FR-022).
- **Provisioned links also return to pending** when the owner first takes the account through an external login provider or DiscourseConnect matched by email, not only through an email token (R10, C3).
- **`embed.js` layout messages** (`discourse-resize`, `discourse-scroll`) still accept the forum's origin with the other of http/https, so a host page whose `discourseUrl` is http keeps working after a redirect to https. Reader messages require the exact origin.
- **A host's feed address is cleared when an admin changes the host's address**, because a feed must be on the host's own site.
- **Team members deleting comments on their articles are exempt from the per-user deletion rate limits**, as moderators are.
- **Sites using DiscourseConnect cannot confirm links**: the forum's fresh-session confirmation is unavailable there. This needs a product decision.
- **On `login_required` sites** the reader endpoints answer only to browsers that also have a forum session, matching `/embed/comments`; the embed session is still what identifies the reader.
- **Rate limits are constants**: invalid tokens 10 a minute per address and 100 a minute per host; account creations 300 an hour per host; pending links 60 an hour per host; link requests 300 an hour per host; key generations and commenter list downloads 10 an hour per user.

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Open confirmations C1 to C11 in research.md do not block these tasks; C1 (claim and option names) is isolated to T040, T052 and T127, and C5 (fetch-layer allowance) to T114
- Commit after each task or logical group; keep T114 as its own commit
- Stop at any checkpoint to validate the story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
