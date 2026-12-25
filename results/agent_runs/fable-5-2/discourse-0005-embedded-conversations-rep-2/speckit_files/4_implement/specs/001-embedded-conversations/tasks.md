---

description: "Task list for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md ("Testing approach") and quickstart.md ("Automated checks") name the specs that carry the feature's security properties, so each story has test tasks. Write them first and see them fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Exact file paths are given in each description
- `R1` … `R17` refer to decisions in research.md; `FR-…` and `SC-…` to spec.md

## Path Conventions

Paths are relative to the repository root. This is the Discourse core monolith: Rails code in `app/`, `lib/`, `config/`, `db/`; the Ember frontend in `frontend/discourse/`; the host-page script in `public/javascripts/embed.js`; RSpec in `spec/`; QUnit in `frontend/discourse/tests/`; type tests in `frontend/discourse/type-tests/`.

Rules that apply to every task (from `CLAUDE.md` and the plan's gates G1–G11):

- Use the named skill where one applies: `discourse-migration`, `discourse-site-settings`, `discourse-service-authoring`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-typescript`, `discourse-writing-html-css`.
- Do not change the JSON:API Kit (`lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/`). Nothing in this list needs it (R14). If a task turns out to need it, stop and report; do not make the change.
- Never use `skip_validations` or `skip_guardian` (R9). Never weaken TLS or the internal-address checks outside `EmbedConversations::HostFetcher` (R11).
- Every new route, job and guardian branch returns early when `embed_conversations_enabled` is off (FR-001).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency, settings and log filtering that everything else relies on

- [X] T001 Declare `gem "jwt"` in `Gemfile` and run `bundle install`; confirm `Gemfile.lock` keeps the already-locked version and gains only the dependency entry (R2)
- [X] T002 Add the four settings to the `embedding` area of `config/site_settings.yml` with descriptions in `config/locales/server.en.yml`, following `data-model.md` Settings: `Settings.embed_conversations_enabled`, `Settings.embed_reader_token_max_age_hours`, `Settings.embed_feed_poll_minutes`, `Settings.embed_comment_box_min_trust_level`; none is client-exposed beyond what the admin UI needs (R17, FR-001, FR-002)
- [X] T003 [P] Add `reader_token`, `embed_session`, `code` and `key` to the filtered parameters in `config/initializers/filter_parameter_logging.rb`, checking the existing entries so nothing already filtered is loosened (FR-018)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the stored "article of a host" link, key storage, team assignment by admins and the host-access scope. Plan phasing order 0.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation

- [X] T004 [P] Model spec for the new host fields, validations and methods (`team_effective?`, `team_member?`, `own_url?`, team eligibility, address rules, dependent clean-up) in `spec/models/embeddable_host_spec.rb`
- [X] T005 [P] Model specs and fabricators for the new tables in `spec/models/embed_host_key_spec.rb`, `spec/models/embed_reader_link_spec.rb`, `spec/models/embed_feed_check_spec.rb`, `spec/fabricators/embed_host_key_fabricator.rb`, `spec/fabricators/embed_reader_link_fabricator.rb`, `spec/fabricators/embed_feed_check_fabricator.rb`
- [X] T006 [P] Spec for host resolution on import, lazy resolution and nulling on host deletion in `spec/models/topic_embed_spec.rb`
- [X] T007 [P] Spec for encrypt/decrypt round trip, tamper failure and fail-closed behaviour on an unreadable key in `spec/lib/embed_conversations/key_vault_spec.rb`
- [X] T008 [P] Guardian spec for `embed_team_host_ids` and host management (current membership, automatic or freely joinable group gives nothing, admin sees all, feature off gives empty set) in `spec/lib/guardian/embed_host_guardian_spec.rb`
- [X] T009 [P] Service spec for `EmbeddableHost::SetTeam` (eligible and ineligible group, removal, log entry, backfill enqueued) in `spec/services/embeddable_host/set_team_spec.rb`
- [X] T010 [P] Request spec additions for `team_group_id` and `intranet_approved` (admin only, 422 for an ineligible group, log entries carry named fields only) in `spec/requests/admin/embeddable_hosts_controller_spec.rb`
- [X] T011 [P] Job specs for the batched, resumable backfill and for the purge job in `spec/jobs/backfill_topic_embed_hosts_spec.rb` and `spec/jobs/purge_embed_conversations_spec.rb`

### Implementation of the foundation

- [X] T012 Migration `db/migrate/<timestamp>_add_conversation_fields_to_embeddable_hosts.rb` adding the columns defined in `data-model.md`: `embeddable_hosts.team_group_id`, `embeddable_hosts.commenting_enabled`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url`, `embeddable_hosts.intranet_approved`, `embeddable_hosts.session_epoch` (additive; follow the `discourse-migration` skill)
- [X] T013 Migration `db/migrate/<timestamp>_add_embeddable_host_id_to_topic_embeds.rb` adding `data-model.md` `topic_embeds.embeddable_host_id` with its index created concurrently (R6, R17)
- [X] T014 Migration `db/migrate/<timestamp>_create_embed_host_keys_reader_links_feed_checks.rb` creating the three tables and indexes from `data-model.md`: `embed_host_keys.embeddable_host_id`, `embed_host_keys.encrypted_key`, `embed_host_keys.status`, `embed_host_keys.expires_at`, `embed_host_keys.created_by_id`, `embed_host_keys.created_at`; `embed_reader_links.embeddable_host_id`, `embed_reader_links.external_id`, `embed_reader_links.user_id`, `embed_reader_links.account_created`, `embed_reader_links.confirmed_at`, `embed_reader_links.confirmation_token_hash`, `embed_reader_links.confirmation_sent_at`, `embed_reader_links.avatar_url`, `embed_reader_links.last_signed_in_at`, `embed_reader_links.last_handoff_at`; `embed_feed_checks.embeddable_host_id`, `embed_feed_checks.checked_at`, `embed_feed_checks.status`, `embed_feed_checks.http_status`, `embed_feed_checks.entry_count`, `embed_feed_checks.imported_count`, `embed_feed_checks.excerpt`
- [X] T015 [P] Implement `EmbedConversations::KeyVault` in `lib/embed_conversations/key_vault.rb` (AES-256-GCM via `ActiveSupport::MessageEncryptor`, purpose-specific salt, 32 random bytes shown as 64 hex characters, decrypt failure returns nil) per R3
- [X] T016 [P] Create `EmbedHostKey` in `app/models/embed_host_key.rb` with the `status` enum and expiry scope from `data-model.md` `embed_host_keys.status` and `embed_host_keys.expires_at`; no attribute of this model is ever serialized or logged (`embed_host_keys.encrypted_key`)
- [X] T017 [P] Create `EmbedReaderLink` in `app/models/embed_reader_link.rb` with associations, `confirmed`/`pending` scopes and the rules listed under `data-model.md` `embed_reader_links` (length of `embed_reader_links.external_id`, `embed_reader_links.avatar_url`; `embed_reader_links.confirmed_at`; uniqueness per host and `external_id`)
- [X] T018 [P] Create `EmbedFeedCheck` in `app/models/embed_feed_check.rb` with the `status` enum from `data-model.md` `embed_feed_checks.status` and the length limit of `embed_feed_checks.excerpt`
- [X] T019 Extend `app/models/embeddable_host.rb`: `team_group` association and the validation rules of `data-model.md` `embeddable_hosts.team_group_id`, `embeddable_hosts.sign_in_url` and `embeddable_hosts.feed_url`; `has_many` keys, reader links and feed check deleted with the host; nullify `topic_embeds.embeddable_host_id` on destroy; `#team_effective?`, `#team_member?(user)`, `#own_url?(url)`; enqueue re-resolution when `host` or `allowed_paths` changes (depends on T012–T018)
- [X] T020 Extend `app/models/topic_embed.rb`: `belongs_to :embeddable_host`, set `data-model.md` `topic_embeds.embeddable_host_id` from `EmbeddableHost.record_for_url` in `TopicEmbed.import`, and add a method that resolves and saves a null value the first time an article is loaded; the host is always derived from the URL on the server (R6)
- [X] T021 Create `lib/guardian/embed_host_guardian.rb` with memoised `embed_team_host_ids` (current membership and a still-eligible group, empty when the feature is off) and `can_manage_embed_host?`; include it in `lib/guardian.rb`; add `User#embed_host_team_member?` in `app/models/user.rb` (R10, FR-032, FR-033)
- [X] T022 Add the scope `EmbeddableHost.manageable_by(guardian)` in `app/models/embeddable_host.rb` (admins: all hosts; others: `embed_team_host_ids`) as the single lookup for host pages (R14, FR-035; depends on T019, T021)
- [X] T023 Add the seven actions listed in `data-model.md` ("Existing entities used unchanged") to `app/models/user_history.rb`, their names to `config/locales/client.en.yml`, and `log_embed_host_*` methods to `app/services/staff_action_logger.rb` that take explicit field lists and never a key or token (R14, FR-060)
- [X] T024 Implement `EmbeddableHost::SetTeam` in `app/services/embeddable_host/set_team.rb` (admin policy, eligibility, log entry, enqueue backfill) with the `discourse-service-authoring` skill (FR-031, FR-032; depends on T019, T023)
- [X] T025 Create the regular job `app/jobs/regular/backfill_topic_embed_hosts.rb` (batched with `find_each`, resumable, optional host scope) and trigger it when `embed_conversations_enabled` is switched on in `config/initializers/014-track-setting-changes.rb` (R6; depends on T020)
- [X] T026 Create the scheduled job `app/jobs/scheduled/purge_embed_conversations.rb` removing `previous` keys past `data-model.md` `embed_host_keys.expires_at` and unconfirmed links older than 30 days (`embed_reader_links.confirmed_at`)
- [X] T027 Update `app/controllers/admin/embeddable_hosts_controller.rb` and `app/serializers/embeddable_host_serializer.rb`: permit `team_group_id` and `intranet_approved`, route team changes through `EmbeddableHost::SetTeam`, log from an explicit field list instead of `saved_changes`, log intranet approval changes, and serialize `team_group_id`, `intranet_approved`, `commenting_enabled` (contracts/http-api.md "Admin"; depends on T023, T024)
- [X] T028 Update the admin host form `frontend/discourse/admin/components/admin-embedding-host-form.gjs` with a team group chooser and the intranet approval control (FormKit), update the `Fields` type in `frontend/discourse/admin/models/embedding.ts` and its type test in `frontend/discourse/type-tests/models/admin-content-test.ts`, and add strings to `config/locales/client.en.yml`
- [X] T029 [P] Add the informational notice for sites whose hosts have no team to `frontend/discourse/admin/templates/admin-embedding/index.gjs` (FR-004, R17)
- [X] T030 Extend the system spec `spec/system/admin_embeddable_hosts_spec.rb` to name and remove a team, toggle intranet approval and see the notice (depends on T028, T029)

**Checkpoint**: Foundation ready — an admin can name a team; hosts, keys, links and article-host links have storage; user stories can now begin

---

## Phase 3: User Story 1 - A host reader comments under the article (Priority: P1) 🎯 MVP

**Goal**: A reader signed in on the host site is recognised in the embed from a reader token and comments under the article, on that host's articles only, with every normal posting check.

**Independent Test**: With commenting on for a host that has a key, load an article page with a valid reader token for a reader new to the forum; an account is created, the comment box appears, and a submitted comment shows in the embed and in the forum topic under that account (quickstart scenarios 1–3, 16).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T031 [P] [US1] Spec for the token rejection matrix (bad signature, `alg: none`, other algorithm, other host's key, expired, future `iat`, missing or mistyped claims, lifetime over the maximum, over 4 KB, previous key inside and outside the grace period, host with no key) in `spec/lib/embed_conversations/reader_token_spec.rb`
- [X] T032 [P] [US1] Spec for new-account resolution (one account and one link under concurrent first use, blocked email or domain, developer email, `must_approve_users`, existing email reports `link_pending` and creates nothing, per-host creation limit) in `spec/lib/embed_conversations/reader_resolver_spec.rb`
- [X] T033 [P] [US1] Specs for session issue, lookup by digest, TTL equal to the token's remaining life and per-request standing checks (suspended, silenced, deactivated, staged, staff, epoch mismatch, link removed, host deleted) in `spec/lib/embed_conversations/embed_session_spec.rb` and `spec/lib/embed_conversations/reader_context_spec.rb`
- [X] T034 [P] [US1] Service specs for create, update and destroy (FR-023 conditions, only the category posting rule set aside and only for the one topic, upload and poll references rejected, own posts only) in `spec/services/embed_conversations/create_comment_spec.rb`, `spec/services/embed_conversations/update_comment_spec.rb`, `spec/services/embed_conversations/destroy_comment_spec.rb`
- [X] T035 [P] [US1] Guardian spec showing `embed_comment_topic_id` satisfies the category posting rule for that topic only and changes nothing else, in `spec/lib/guardian/post_guardian_spec.rb`
- [X] T036 [US1] Request specs in `spec/requests/embed_controller_spec.rb` for `POST /embed/comments` and the comment JSON endpoints per contracts/http-api.md: origin and `embed_url` binding, visitor view on any invalid credential, `Cache-Control: no-store, private`, comment scope (another host's article, ordinary topic, message, staff-only category all 403), status codes 201/202/204/403/404/422/429, forum cookie ignored, token and session absent from logs, and feature off (303 to the GET, JSON endpoints 404)
- [X] T037 [US1] System spec for the embed in a real cross-origin iframe (new reader signs in, "Commenting as", comment appears, edit and delete own comment, visitor sees **Sign in to comment**) in `spec/system/embed_conversations_spec.rb`

### Implementation for User Story 1

- [X] T038 [P] [US1] Implement `EmbedConversations::ReaderToken` in `lib/embed_conversations/reader_token.rb` per contracts/reader-token.md and R2 (HS256 pinned, host looked up from the unverified claim, current key then unexpired previous key, claim and lifetime rules, one undifferentiated failure result)
- [X] T039 [P] [US1] Implement `EmbedConversations::EmbedSession` in `lib/embed_conversations/embed_session.rb` (opaque 32-byte value stored under its SHA-256 in Redis with host, link, user, `data-model.md` `embeddable_hosts.session_epoch` and expiry; TTL = token remainder) per R4
- [X] T040 [US1] Implement `EmbedConversations::ReaderResolver` in `lib/embed_conversations/reader_resolver.rb` for existing confirmed links and for new readers per R7 "New reader": `DistributedMutex` by host and reader id and by normalised email, user and link in one transaction with `data-model.md` `embed_reader_links.account_created` true and `embed_reader_links.confirmed_at` set, the unconfirmed signup `EmailToken` that is not emailed, no account for developer emails, normal `User` validations, per-host `RateLimiter` with an admin problem entry when exceeded; an email that matches any existing account returns `link_pending` and creates nothing (depends on T038)
- [X] T041 [US1] Implement `EmbedConversations::ReaderContext` in `lib/embed_conversations/reader_context.rb` with the per-request checks of R4, a fresh guardian for the user, and `#article_topic!(embed_url)` that requires the topic's stored host to equal the session's host (FR-007, FR-016; depends on T039)
- [X] T042 [US1] Add `embed_comment_topic_id` to `lib/guardian.rb` and make `can_create_post_in_topic?` in `lib/guardian/post_guardian.rb` treat the category's post-creation rule as met for exactly that topic id (R9, FR-022)
- [X] T043 [P] [US1] Implement `EmbedConversations::CreateComment` in `app/services/embed_conversations/create_comment.rb`: FR-023 policies, minimum trust level from `embed_comment_box_min_trust_level`, reject `upload://` references and poll blocks, then `NewPostManager` with only `raw` and `topic_id` (depends on T041, T042)
- [X] T044 [P] [US1] Implement `EmbedConversations::UpdateComment` and `EmbedConversations::DestroyComment` in `app/services/embed_conversations/update_comment.rb` and `app/services/embed_conversations/destroy_comment.rb` through `PostRevisor` and `PostDestroyer` with the reader's ordinary guardian, own posts in the session host's articles only (FR-026; depends on T041)
- [X] T045 [US1] Add routes in `config/routes.rb` for `POST /embed/comments`, `POST /embed/comments/create`, `PUT /embed/comments/:post_id` and `DELETE /embed/comments/:post_id`
- [X] T046 [US1] Extend `app/controllers/embed_controller.rb` with `reader_comments`: feature check (303 to the GET when off), host from `Origin` or `Referer` and from `embed_url` (R5, not relaxed by `embed_any_origin`), token or `embed_session` credential, resolver, session issue, reader state per contracts/reader-token.md, lazy host resolution and the existing retrieve-topic path for an unknown article, invalid-token rate limits per IP and per host, `no-store, private`, never `discourse_expires_in` (depends on T038–T041, T045)
- [X] T047 [US1] Add the JSON actions create, update and destroy to `app/controllers/embed_controller.rb`, authenticated only by the `Discourse-Embed-Session` header, topic found from `embed_url`, response bodies and status codes per contracts/http-api.md, one generic 403 body (depends on T043, T044, T046)
- [X] T048 [US1] Split `app/views/embed/comments.html.erb` into `app/views/embed/_comment_list.html.erb`, `app/views/embed/_comment_box.html.erb` and `app/views/embed/_reader_notice.html.erb`, shared by GET and POST; render `data-reader-state`, the session value and the host origin as page data on the POST only; show the comment box only when FR-021 holds; show **Sign in to comment** to visitors when commenting is on; all names and addresses escaped; strings in `config/locales/server.en.yml`
- [X] T049 [P] [US1] Update `public/javascripts/embed.js` per contracts/embed-script.md: `readerToken` (string, function or promise), form POST into a named iframe, `onSignIn`, `DiscourseEmbed.setReaderToken`, exact `e.origin` and `e.source` checks, `discourse-embed-sign-in` and `discourse-embed-ready` handling, sign-in address used only when `http`/`https`; keep ES5-compatible syntax; `fullApp` and `topicId` modes ignore the token (R1, R16, FR-019, FR-020)
- [X] T050 [US1] Update `frontend/discourse/scripts/js/embed-application.js`: submit, edit and delete comments with the session header, re-render by form POST of `embed_session`, sign-in button message, target origin set to the server-resolved host origin (never `*` with reader features), ignore messages not from `window.parent` at that origin, no `innerHTML` for reader-supplied text (depends on T047, T048)
- [X] T051 [P] [US1] Add BEM styles for the comment box, reader notices and sign-in button to `app/assets/stylesheets/embed.scss`

**Checkpoint**: A new reader can sign in through a token and comment; existing-account emails get the visitor view with `link_pending`

---

## Phase 4: User Story 2 - An existing forum member keeps one identity (Priority: P1)

**Goal**: A token carrying an existing member's email never creates a second account and never signs the reader in until the account's owner confirms the link once; staff accounts are never signed in; token-created accounts carry no email-based privilege.

**Independent Test**: Issue a token with an existing member's email: the member is asked once to confirm and afterwards comments as their own account. Issue a token with an admin's email: the admin is never signed in (quickstart scenarios 4–6).

### Tests for User Story 2 ⚠️

- [X] T052 [P] [US2] Extend `spec/lib/embed_conversations/reader_resolver_spec.rb` for existing accounts: pending link and one email, no second account, same result and no link for staff, same result for staged, second host with the same email needs its own confirmation, later tokens with a different email, name or avatar keep the link and change nothing on a pre-existing account, re-send limit and per-host daily cap
- [X] T053 [P] [US2] Spec that a token-created account is not added to groups by email domain, redeems no invitation and gains them only after confirming through the forum, in `spec/lib/embed_conversations/reader_resolver_spec.rb` and `spec/models/user_spec.rb` (FR-011, quickstart scenario 6)
- [X] T054 [P] [US2] Service spec for `EmbedConversations::ConfirmReaderLink` (token path, signed-in owner path, single use, expired or unknown token, not the owner) in `spec/services/embed_conversations/confirm_reader_link_spec.rb`
- [X] T055 [P] [US2] Request spec for every row of contracts/http-api.md "Link confirmation" (GET does not confirm, POST confirms once, generic page for a bad token, pending list and confirm/decline limited to the owner) in `spec/requests/embed_reader_links_controller_spec.rb`
- [X] T056 [P] [US2] Job spec for the avatar update (token-created accounts only, oversized or non-image input, internal address refused, failure keeps the previous avatar) in `spec/jobs/update_embed_reader_avatar_spec.rb`
- [X] T057 [P] [US2] Specs that links are deleted on destroy and anonymise and repointed or dropped on merge, in `spec/services/user_destroyer_spec.rb`, `spec/services/user_anonymizer_spec.rb`, `spec/services/user_merger_spec.rb`
- [X] T058 [US2] Request spec additions in `spec/requests/embed_controller_spec.rb`: `link_pending` gives the visitor view with the explanation and no session, cannot comment or read members-only comments; an account promoted to staff after linking loses embed sign-in on the next request (SC-007)

### Implementation for User Story 2

- [X] T059 [US2] Extend `lib/embed_conversations/reader_resolver.rb` with the existing-account branch of R7: unconfirmed link with `data-model.md` `embed_reader_links.account_created` false and `embed_reader_links.confirmation_token_hash`, one email to the account's own primary address limited by `embed_reader_links.confirmation_sent_at` and a per-host daily cap, no link at all for staff accounts, one `link_pending` outcome for ordinary, staff and staged accounts, and no change to the linked user, its email, name or avatar from later tokens (FR-012, FR-013, FR-014)
- [X] T060 [P] [US2] Add `confirm_embed_reader_link` to `app/mailers/user_notifications.rb` with its subject and body in `config/locales/server.en.yml`, naming the host and linking to the confirmation page
- [X] T061 [P] [US2] Implement `EmbedConversations::ConfirmReaderLink` in `app/services/embed_conversations/confirm_reader_link.rb` (sets `data-model.md` `embed_reader_links.confirmed_at`, clears `embed_reader_links.confirmation_token_hash`, refuses staff accounts)
- [X] T062 [US2] Create `app/controllers/embed_reader_links_controller.rb`, `app/views/embed_reader_links/confirm.html.erb` and the `embed-links` routes in `config/routes.rb` per contracts/http-api.md "Link confirmation" (confirmation by POST with CSRF, 204 for confirm and delete; depends on T061)
- [X] T063 [US2] Create `frontend/discourse/app/components/user-preferences/embed-reader-links.gjs` listing pending links with confirm and decline, render it from `frontend/discourse/app/templates/preferences/account.gjs`, and add strings to `config/locales/client.en.yml` (depends on T062)
- [X] T064 [P] [US2] Create `app/jobs/regular/update_embed_reader_avatar.rb` using `FileHelper.download` and `UploadCreator` with `type: "avatar"`, never with the intranet allowance, failures logged and ignored (R8, FR-015)
- [X] T065 [US2] In `lib/embed_conversations/reader_resolver.rb`, enqueue the avatar job only when `data-model.md` `embed_reader_links.account_created` is true and the token's address differs from `embed_reader_links.avatar_url` (depends on T059, T064)
- [X] T066 [P] [US2] Delete reader links in `app/services/user_destroyer.rb` and `app/services/user_anonymizer.rb`, and repoint them in `app/services/user_merger.rb`, dropping any that would collide on host and `external_id`
- [X] T067 [US2] Render the "account exists" explanation for `link_pending` and the neutral message for `not_allowed` in `app/views/embed/_reader_notice.html.erb` with strings in `config/locales/server.en.yml` (one text for ordinary, staff and staged accounts, R7)

**Checkpoint**: US1 and US2 together are the releasable P1 increment

---

## Phase 5: User Story 3 - Members-only articles keep members-only comments (Priority: P2)

**Goal**: Comment content on an article in a read-restricted category reaches only readers whose account can read the category; everyone else gets the count and the teaser, and no reader-specific response is ever shared.

**Independent Test**: Load the same members-only article as a subscriber, a signed-in non-subscriber and a visitor, alternating rapidly; only the subscriber ever sees comment content (quickstart scenario 7).

### Tests for User Story 3 ⚠️

- [X] T068 [US3] Request spec in `spec/requests/embed_controller_spec.rb` run with the anonymous cache middleware enabled: interleave member POST, non-member POST and visitor GET against one restricted article and assert the visitor and non-member bodies contain no post text, author name, avatar or excerpt; the GET teaser is cacheable and the POST is `no-store`; group membership added or removed takes effect on the next load with the same session; a non-member cannot create a comment (SC-005, FR-028–FR-030)
- [X] T069 [P] [US3] Add the three-reader alternation scenario to the system spec `spec/system/embed_conversations_spec.rb`

### Implementation for User Story 3

- [X] T070 [P] [US3] Create `app/views/embed/_teaser.html.erb` (reply count and "Members can join this conversation") with its string in `config/locales/server.en.yml` and BEM styles in `app/assets/stylesheets/embed.scss`
- [X] T071 [US3] Change `comments` (GET) in `app/controllers/embed_controller.rb` to render the teaser instead of the error page when the feature is on, the topic is an article of a host and the visitor cannot see it; read only the reply count and build no `TopicView` for the restricted topic (R12; depends on T070)
- [X] T072 [US3] In `reader_comments` in `app/controllers/embed_controller.rb`, build the `TopicView` with the reader context's guardian and render the teaser for a signed-in reader who cannot see the topic, with no comment box (FR-028, FR-029; depends on T071)

**Checkpoint**: Members-only articles are safe to embed

---

## Phase 6: User Story 4 - A host team sets up and runs its host (Priority: P2)

**Goal**: Non-staff members of a host's team manage the key, commenting switch, sign-in address, feed address and category from their own host page, and nobody else can see or change the host.

**Independent Test**: As a non-staff team member, complete setup on the host page end to end; as a member of another team and as an ordinary member, confirm the same host cannot be seen or changed (quickstart scenarios 8, 9).

### Tests for User Story 4 ⚠️

- [X] T073 [P] [US4] Service specs for settings, rotation and revocation (allowed category set, address rules, previous key expires in one hour, revoke deletes both keys and bumps the epoch, log entries with field names and no key) in `spec/services/embeddable_host/update_settings_spec.rb`, `spec/services/embeddable_host/rotate_key_spec.rb`, `spec/services/embeddable_host/revoke_keys_spec.rb`
- [X] T074 [P] [US4] Request spec in `spec/requests/embed_hosts_controller_spec.rb`: identical 404 for another team's member, an ordinary member, a removed member, a team whose group became freely joinable and an unknown id; admin-only fields sent to `PUT` are ignored; the key appears only in the 201 of `POST …/key.json`; no body contains key material, an email or an IP address; 404 for every route with the feature off
- [X] T075 [P] [US4] Serializer spec for `embed_host_count` (present only with the feature on and a positive count) in `spec/serializers/current_user_serializer_spec.rb`
- [X] T076 [P] [US4] QUnit component tests for the settings form and key panel (key shown once, read-only admin fields, problems list) in `frontend/discourse/tests/integration/components/embed-host/settings-form-test.gjs` and `frontend/discourse/tests/integration/components/embed-host/key-panel-test.gjs`
- [X] T077 [US4] System spec in `spec/system/embed_host_page_spec.rb`: a team member opens **Embedding** from the user menu, generates and rotates the key, turns commenting on, sets the sign-in address and category; another member cannot reach the page

### Implementation for User Story 4

- [X] T078 [P] [US4] Implement `EmbeddableHost::UpdateSettings` in `app/services/embeddable_host/update_settings.rb` for `data-model.md` `embeddable_hosts.commenting_enabled`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url` and `category_id`; narrowing for this task: `category_id` must be in the allowed set of R14 (team group may create topics there and the acting member can see it); log changed field names (FR-038–FR-041, FR-046)
- [X] T079 [P] [US4] Implement `EmbeddableHost::RotateKey` in `app/services/embeddable_host/rotate_key.rb` following the state transitions under `data-model.md` `embed_host_keys` (`embed_host_keys.status`, `embed_host_keys.expires_at`, `embed_host_keys.created_by_id`); returns the plain key once; logs generate or rotate (FR-036)
- [X] T080 [P] [US4] Implement `EmbeddableHost::RevokeKeys` in `app/services/embeddable_host/revoke_keys.rb`: delete current and previous keys and increment `data-model.md` `embeddable_hosts.session_epoch`; log the revocation (FR-037)
- [X] T081 [P] [US4] Create `app/serializers/embed_host_serializer.rb` with exactly the host page fields of contracts/http-api.md (`key` as presence and times only, `allowed_category_ids`, `problems`, admin-owned fields read-only), leaving `feed_check` for US6
- [X] T082 [US4] Create `app/controllers/embed_hosts_controller.rb` with index, show, update, key create and key destroy, every lookup through `EmbeddableHost.manageable_by(guardian)` raising `Discourse::NotFound`, its own strong-parameter list, 201 for a new key and 204 for revoke; add the `embed-hosts` routes to `config/routes.rb` (depends on T078–T081)
- [X] T083 [P] [US4] Add `embed_host_count` to `app/serializers/current_user_serializer.rb` and update the user `Fields` type in `frontend/discourse/app/models/user.ts` with its type test in `frontend/discourse/type-tests/models/user-test.ts`
- [X] T084 [US4] Add the `embed-hosts` routes to `frontend/discourse/app/routes/app-route-map.js` and create `frontend/discourse/app/routes/embed-hosts.js`, `frontend/discourse/app/routes/embed-hosts/index.js`, `frontend/discourse/app/routes/embed-hosts/show.js`, `frontend/discourse/app/templates/embed-hosts/index.gjs` and `frontend/discourse/app/templates/embed-hosts/show.gjs` (ui-kit primitives; a 404 from the server shows the normal not-found page; depends on T082)
- [X] T085 [P] [US4] Create `frontend/discourse/app/components/embed-host/settings-form.gjs` with FormKit: commenting switch, sign-in address, feed address, category chooser limited to `allowed_category_ids`; domain, allowed paths, team and intranet approval shown read-only; problems list
- [X] T086 [P] [US4] Create `frontend/discourse/app/components/embed-host/key-panel.gjs`: generate, rotate, revoke with confirmation, one-time display of the new key with copy, "key generated at" and previous-key expiry; the key is held only in component state
- [X] T087 [US4] Add the **Embedding** link to `frontend/discourse/app/components/user-menu/profile-tab-content.gjs` when `embed_host_count` is positive, and add all host page strings to `config/locales/client.en.yml` in sentence case (FR-034; depends on T083, T084)

**Checkpoint**: A team can set its host up without an admin

---

## Phase 7: User Story 5 - A host team moderates the comments under its articles (Priority: P3)

**Goal**: Team members handle flags and use hide, delete, close, pin within the category and unlist on their hosts' article topics, and on nothing else.

**Independent Test**: As a non-staff team member, handle a flag on a comment under one of the host's articles; then try the same tools on a topic in the same category that is not one of the host's articles and confirm they are unavailable (quickstart scenarios 10, 11).

### Tests for User Story 5 ⚠️

- [X] T088 [P] [US5] Guardian matrix in `spec/lib/guardian/embed_host_guardian_spec.rb` for a team member on an article of their host, another topic in the same category and another host's article: allowed — close/open, pin and unpin within the category, list/unlist, review, delete and recover comments; denied — split/merge/move, editing others' posts or the topic, category or tag change, deleting the topic or its first post, global pin, anything on a user; rights gone after leaving the group, team removal, host deletion; kept for earlier articles after a category change
- [X] T089 [P] [US5] Model spec for the team branch of `Reviewable.viewable_by`, notifications and pending counts (flagged and queued posts in team articles only) in `spec/models/reviewable_spec.rb`
- [X] T090 [P] [US5] Request spec in `spec/requests/reviewables_controller_spec.rb`: a team member lists and acts on a flag in their host's article, sees no user-level actions, gets no email or IP address in any payload, and sees nothing for other topics; actions appear in `UserHistory` and `ReviewableHistory`; the reader-facing notice does not name the team (FR-045, FR-055, FR-061)
- [X] T091 [P] [US5] Spec that category moderation groups granted by staff are untouched when a host is deleted or loses its team, in `spec/models/embeddable_host_spec.rb` (FR-044)

### Implementation for User Story 5

- [X] T092 [US5] Add `is_embed_host_team_moderator?(topic)` to `lib/guardian/embed_host_guardian.rb` (topic's `data-model.md` `topic_embeds.embeddable_host_id` in `embed_team_host_ids` and the user can see the topic)
- [X] T093 [US5] Add explicit team branches in `lib/guardian/topic_guardian.rb` for close/open, pin and unpin within the category, list/unlist and `can_review_topic?` only; do not reuse the group-moderator alias block (R10; depends on T092)
- [X] T094 [US5] Add explicit team branches in `lib/guardian/post_guardian.rb` for deleting and recovering comments (never the first post) and seeing flags on them (R10; depends on T092)
- [X] T095 [US5] Extend `app/models/reviewable.rb`: team branch in `viewable_by` limited to `ReviewableFlaggedPost` and `ReviewableQueuedPost` whose topic is an article of one of the user's team hosts; include the team group in `notify_users` and the pending-count publication (depends on T092)
- [X] T096 [US5] Open the review queue gate for team members next to `category_group_moderator?` in `lib/guardian/user_guardian.rb` (`can_see_review_queue?`) and in the review-related attributes of `app/serializers/current_user_serializer.rb`, keeping the user `Fields` type in `frontend/discourse/app/models/user.ts` and its type test in step if the payload changes (depends on T095)
- [X] T097 [US5] Audit the serializers used for the two reviewable types under a team member's guardian and remove any path that exposes an email or IP address, in `app/serializers/reviewable_flagged_post_serializer.rb`, `app/serializers/reviewable_queued_post_serializer.rb` and the user serializer they embed (FR-055; verified by T090)

**Checkpoint**: Team moderation works and is scoped to the host's articles

---

## Phase 8: User Story 6 - New articles open for comments as soon as they are published (Priority: P3)

**Goal**: A host's feed is checked on a schedule, topics are created and updated for that host's own articles, the result is visible on the host page, and no request can reach an internal address that an admin has not approved.

**Independent Test**: Set a feed for a host, publish an entry and see a topic within one polling interval; point the feed at an internal or unrelated address and see it refused with a clear status and no content shown (quickstart scenarios 12, 13).

### Tests for User Story 6 ⚠️

- [X] T098 [P] [US6] Spec for the thread-scoped allowance (exact hostname only, ends with the block, not visible to other threads) in `spec/lib/final_destination/ssrf_detector_spec.rb`
- [X] T099 [P] [US6] Spec for the fetch wrapper (redirect to an internal address, redirect off the host's domain, address resolving internally at connect time, 5 MB cap enforced while reading, timeouts, intranet allowance reaches the host's own name and nothing else internal) in `spec/lib/embed_conversations/host_fetcher_spec.rb`
- [X] T100 [P] [US6] Spec for RSS 2.0, Atom 1.0 and sitemap parsing, `DOCTYPE` rejection, malformed input and ignored pagination links in `spec/lib/embed_conversations/feed_parser_spec.rb`
- [X] T101 [P] [US6] Service spec for `EmbeddableHost::CheckFeed` (foreign links ignored, at most 100 new entries, changed entries update only this host's embeds, `category_invalid`, every status of the result, excerpt stored only for a response from the host's own domain) in `spec/services/embeddable_host/check_feed_spec.rb`
- [X] T102 [P] [US6] Job specs (due hosts only, no double enqueue, per-host mutex, one failing host does not stop others, feature off) in `spec/jobs/poll_embed_feeds_spec.rb` and `spec/jobs/check_embed_feed_spec.rb`
- [X] T103 [US6] Request spec additions for `POST /embed-hosts/:id/feed-check.json` (204, rate limited, 404 for outsiders) and the `feed_check` block in `spec/requests/embed_hosts_controller_spec.rb`

### Implementation for User Story 6

- [X] T104 [P] [US6] Add `FinalDestination::SSRFDetector.with_allowed_internal_host(hostname)` in `lib/final_destination/ssrf_detector.rb`, making `host_bypasses_checks?` true for that exact hostname inside the block on the current thread only (R11, FR-048)
- [X] T105 [US6] Implement `EmbedConversations::HostFetcher` in `lib/embed_conversations/host_fetcher.rb` per R11 points 1–4: `FinalDestination.with_url_policy` pinned to the host's own domain, `FinalDestination#get` and `FinalDestination::HTTP`, chunked read stopping at 5 MB, open and total timeouts with an overall deadline, the intranet allowance only when `data-model.md` `embeddable_hosts.intranet_approved` is true; returns a status that maps onto `embed_feed_checks.status` (FR-047, FR-051; depends on T104)
- [X] T106 [P] [US6] Implement `EmbedConversations::FeedParser` in `lib/embed_conversations/feed_parser.rb` (bundled `rss` gem for RSS and Atom, `Nokogiri::XML` in safe mode for sitemaps, reject any `DOCTYPE` before parsing, return link and date per entry)
- [X] T107 [US6] Implement `EmbeddableHost::CheckFeed` in `app/services/embeddable_host/check_feed.rb`: re-validate `data-model.md` `embeddable_hosts.feed_url`, fetch, parse, keep entries that resolve to this host, import up to 100 new entries with `TopicEmbed.import_remote` inside the fetcher's policy block into the host's category when it is still valid, re-import changed entries only when the embed's `topic_embeds.embeddable_host_id` is this host, and overwrite the host's row with `embed_feed_checks.checked_at`, `embed_feed_checks.status`, `embed_feed_checks.http_status`, `embed_feed_checks.entry_count`, `embed_feed_checks.imported_count` and `embed_feed_checks.excerpt` (FR-049, FR-050, FR-052; depends on T105, T106)
- [X] T108 [US6] Create `app/jobs/regular/check_embed_feed.rb` (per-host `DistributedMutex`, low-priority queue) and `app/jobs/scheduled/poll_embed_feeds.rb` (every 5 minutes; enqueue hosts whose last check is older than `embed_feed_poll_minutes`, using the `embed_feed_last_enqueued` Redis record of data-model.md) (depends on T107)
- [X] T109 [US6] Create `app/serializers/embed_feed_check_serializer.rb`, add `feed_check` to `app/serializers/embed_host_serializer.rb`, and add the rate-limited `feed_check` action to `app/controllers/embed_hosts_controller.rb` with its route in `config/routes.rb`
- [X] T110 [US6] Create `frontend/discourse/app/components/embed-host/feed-status.gjs` showing time, status, entry counts and the excerpt as escaped plain text with a "Check now" button, render it from `frontend/discourse/app/templates/embed-hosts/show.gjs`, add strings for each status to `config/locales/client.en.yml`, and add a QUnit test in `frontend/discourse/tests/integration/components/embed-host/feed-status-test.gjs`

**Checkpoint**: Feeds create topics safely and teams can diagnose them

---

## Phase 9: User Story 7 - Continue on the forum already signed in (Priority: P3)

**Goal**: **Open full discussion** opens the topic in a new tab with an eligible reader signed in as the same account, through a single-use hand-off that only the reader's click can start.

**Independent Test**: As a signed-in host reader, click **Open full discussion** and arrive signed in as the same account; repeat for a staff account and an account with two-factor sign-in and arrive not signed in (quickstart scenario 14).

### Tests for User Story 7 ⚠️

- [X] T111 [P] [US7] Spec for code issue and atomic consumption, 3-minute and 60-second lifetimes, and eligibility (staff, TOTP, security keys, standing) in `spec/lib/embed_conversations/handoff_spec.rb`
- [X] T112 [US7] Request spec additions in `spec/requests/embed_controller_spec.rb` for the three hand-off endpoints: replay refused, expired code, wrong or missing `Origin`, existing forum session for a different account left in place, same account left alone, eligibility re-checked at `finish`, fallback 303 to the topic signed out, code never in an address
- [X] T113 [US7] Add the full click-through and its signed-out fallback to the system spec `spec/system/embed_conversations_spec.rb` (open risk in research.md)

### Implementation for User Story 7

- [X] T114 [US7] Implement `EmbedConversations::Handoff` in `lib/embed_conversations/handoff.rb` per R13 using the `embed_handoff` and `embed_handoff_finish` Redis records of data-model.md, and record `data-model.md` `embed_reader_links.last_handoff_at` on a completed hand-off (FR-058, FR-059)
- [X] T115 [US7] Add `handoff`, `handoff_redeem` and `handoff_finish` to `app/controllers/embed_controller.rb` with routes in `config/routes.rb` per contracts/http-api.md (`Origin` must be the forum's own origin, `HttpOnly` `Secure` one-time cookie, 303 redirects, `log_on_user` only when the browser has no forum session; depends on T114)
- [X] T116 [US7] Render **Open full discussion** as a form with `target="_blank"` in `app/views/embed/_comment_list.html.erb` and request the code on pointer enter, focus or touch start in `frontend/discourse/scripts/js/embed-application.js`; without a code the form opens the topic signed out (FR-057; depends on T115)

**Checkpoint**: Eligible readers continue on the forum in one click

---

## Phase 10: User Story 8 - A host team sees how its host is doing (Priority: P4)

**Goal**: The host page shows 30-day figures and offers a commenter list that contains public details only.

**Independent Test**: With comments from several readers on a host's articles, open the host page and download the list; verify the counts and that no column or page element contains an email or IP address (quickstart scenario 15).

### Tests for User Story 8 ⚠️

- [X] T117 [P] [US8] Specs for the figures and the list (exact columns and order, `name` blank when names are not public, `reader_id` only from this host's link, formula-leading values prefixed, 366-day limit) in `spec/lib/embed_conversations/stats_spec.rb` and `spec/lib/embed_conversations/commenter_list_spec.rb`
- [X] T118 [US8] Request spec additions in `spec/requests/embed_hosts_controller_spec.rb` for `stats.json` and `commenters.csv`: 404 for outsiders, rate limit, download logged with actor, host and period, no email or IP address anywhere in either body (SC-006)

### Implementation for User Story 8

- [X] T119 [P] [US8] Implement `EmbedConversations::Stats` in `lib/embed_conversations/stats.rb` (SQL over posts joined through `data-model.md` `topic_embeds.embeddable_host_id`, cached per host for 10 minutes; totals from `embed_reader_links.last_signed_in_at` and `embed_reader_links.last_handoff_at`) per R15 and FR-053
- [X] T120 [P] [US8] Implement `EmbedConversations::CommenterList` in `lib/embed_conversations/commenter_list.rb` producing the columns of contracts/http-api.md from its own query, never the admin user export columns, with formula-safe cells (FR-054–FR-056)
- [X] T121 [US8] Update `data-model.md` `embed_reader_links.last_signed_in_at` at most once a day per link when a session is issued, in `lib/embed_conversations/reader_resolver.rb`
- [X] T122 [US8] Add `stats` and `commenters` (CSV, period validation, rate limit, `log_embed_host_commenter_export`) to `app/controllers/embed_hosts_controller.rb` with routes in `config/routes.rb` (depends on T119, T120)
- [X] T123 [US8] Create `frontend/discourse/app/components/embed-host/stats.gjs` with the figures and a period picker for the download, render it from `frontend/discourse/app/templates/embed-hosts/show.gjs`, add strings to `config/locales/client.en.yml`, and add a QUnit test in `frontend/discourse/tests/integration/components/embed-host/stats-test.gjs`

**Checkpoint**: All user stories are independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span several stories

- [X] T124 [P] Feature-off sweep in `spec/requests/embed_controller_spec.rb`, `spec/requests/embed_hosts_controller_spec.rb` and `spec/requests/embed_reader_links_controller_spec.rb`: with `embed_conversations_enabled` off, `GET /embed/comments` output matches today's, every new route answers 404 (or the documented 303), jobs do nothing and guardian team sets are empty (FR-001, quickstart scenario 16)
- [X] T125 [P] Secret-leak sweep: a spec in `spec/requests/embed_hosts_controller_spec.rb` that exercises generate, rotate, revoke, settings and team changes and asserts no `UserHistory` row, log line or response other than the one-time 201 contains a key or token (FR-018, FR-060)
- [X] T126 Query review of the per-reader page in `app/controllers/embed_controller.rb` and of the review-queue team branch in `app/models/reviewable.rb`: preload to remove N+1, confirm index use with `explain`, and add a query-count assertion to `spec/requests/embed_controller_spec.rb` (SC-004)
- [X] T127 Run the automated checks listed in `specs/001-embedded-conversations/quickstart.md` plus `pnpm lint:types`, and fix failures
- [ ] T128 Walk through scenarios 1–16 of `specs/001-embedded-conversations/quickstart.md` against a local forum and a second origin, recording any deviation
- [X] T129 Run `bin/lint --fix` on every changed file (or `bin/lint --fix --recent`)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on US1 (extends the resolver, the reader notice and the embed controller)
- **US3 (Phase 5)**: Depends on US1 (reader POST and reader context)
- **US4 (Phase 6)**: Depends on Foundational only
- **US5 (Phase 7)**: Depends on Foundational only
- **US6 (Phase 8)**: Depends on US4 (host page, feed address setting, host serializer and controller)
- **US7 (Phase 9)**: Depends on US1 and US2 (session, staff exclusion, confirmed links)
- **US8 (Phase 10)**: Depends on US4 (host page); the "continued on the forum" share is zero until US7 ships
- **Polish (Phase 11)**: Depends on every story that is being released

```text
Setup → Foundational ─┬─► US1 ─┬─► US2 ──► US7
                      │        └─► US3
                      ├─► US4 ─┬─► US6
                      │        └─► US8
                      └─► US5
```

### User Story Dependencies

- **US1 (P1)**: Independent after the foundation. A key for manual testing can be created with the fabricator or `EmbedConversations::KeyVault` in a console until US4 provides the host page.
- **US2 (P1)**: Builds on US1. US1 alone never links a token to an existing account, so US1 can be merged first.
- **US3 (P2)**: Builds on US1; independent of US2 for new readers.
- **US4 (P2)**, **US5 (P3)**: Independent of the reader stories; can be built in parallel with them.
- **US6 (P3)**, **US8 (P4)**: Extend the US4 host page.
- **US7 (P3)**: Needs US1 and US2.

### Within Each User Story

- Tests are written first and must fail before implementation
- Lib classes and models before services, services before controllers, controllers before views and scripts
- Tasks that name the same file run in the order listed

### Parallel Opportunities

- T003 alongside T002
- Foundation tests T004–T011 together; then T015–T018 together after the migrations
- In US1: T031–T035 together; T038 and T039 together; T043 and T044 together; T049 and T051 alongside the controller work
- In US2: T052–T057 together; T060, T061, T064 and T066 together
- In US4: T073–T076 together; T078–T081 together; T085 and T086 together
- In US5: T088–T091 together
- In US6: T098–T102 together; T104 and T106 together
- Across stories: once the foundation is done, US1, US4 and US5 can be staffed at the same time. `config/routes.rb`, `config/locales/*.en.yml`, `app/controllers/embed_controller.rb` and `app/controllers/embed_hosts_controller.rb` are touched by several stories, so merge those in story order.

---

## Parallel Example: User Story 1

```bash
# Launch the lib, service and guardian specs for User Story 1 together:
Task: "Spec for the token rejection matrix in spec/lib/embed_conversations/reader_token_spec.rb"
Task: "Spec for new-account resolution in spec/lib/embed_conversations/reader_resolver_spec.rb"
Task: "Specs for session and standing checks in spec/lib/embed_conversations/embed_session_spec.rb and reader_context_spec.rb"
Task: "Service specs for create, update and destroy in spec/services/embed_conversations/"
Task: "Guardian spec for embed_comment_topic_id in spec/lib/guardian/post_guardian_spec.rb"

# Then the independent lib classes:
Task: "Implement EmbedConversations::ReaderToken in lib/embed_conversations/reader_token.rb"
Task: "Implement EmbedConversations::EmbedSession in lib/embed_conversations/embed_session.rb"

# And, while the controller is being written:
Task: "Update public/javascripts/embed.js per contracts/embed-script.md"
Task: "Add BEM styles to app/assets/stylesheets/embed.scss"
```

## Parallel Example: User Story 4

```bash
Task: "Implement EmbeddableHost::UpdateSettings in app/services/embeddable_host/update_settings.rb"
Task: "Implement EmbeddableHost::RotateKey in app/services/embeddable_host/rotate_key.rb"
Task: "Implement EmbeddableHost::RevokeKeys in app/services/embeddable_host/revoke_keys.rb"
Task: "Create app/serializers/embed_host_serializer.rb"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

Both are P1 in spec.md, and US2 holds the account-safety rules for existing members, so the releasable MVP is the pair.

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1 — **STOP and VALIDATE** with quickstart scenarios 1–3 and 16; this can be demonstrated internally on its own
4. Complete Phase 4: User Story 2 — validate with quickstart scenarios 4–6
5. Enable for design partners only after both pass. Until US4 ships, an admin or developer has to create the host's key from a console.

### Incremental Delivery

1. Setup + Foundational → admins can name teams
2. US1 + US2 → readers comment under one identity (MVP)
3. US3 → members-only articles
4. US4 → teams set up their own hosts (needed before the design-partner beta, since it removes the console step)
5. US5 → team moderation
6. US6 → feeds
7. US7 → hand-off to the forum
8. US8 → figures and commenter list

The setting stays off by default throughout, so each step can be merged without changing behaviour for existing sites.

### Parallel Team Strategy

After the foundation:

- Developer A: US1 → US2 → US7 (reader path, `EmbedController`)
- Developer B: US4 → US6 → US8 (host page, `EmbedHostsController`)
- Developer C: US5, then US3 once US1 has landed

---

## Notes

- [P] tasks touch different files and have no dependency on an unfinished task
- Field limits, nullability, defaults and enum values are defined once in `data-model.md`; tasks cite the field and do not repeat the rule
- Decisions made while generating this list, since nobody was available to ask:
  - **Tests are included**, because plan.md and quickstart.md specify them as the carrier of the security properties.
  - **The unconfirmed signup `EmailToken` and the developer-email refusal are implemented in US1 (T040)**, not US2 as the plan's phasing table lists "email-privilege handling". They are part of creating the account, and placing them there means no build of US1 can create an account that picks up email-based privileges. US2 keeps the specs that prove acceptance scenario 2.8 (T053).
  - **The purge job (T026) is foundational**, because it serves both keys (US4) and pending links (US2).
  - **`last_signed_in_at` is written in US8 (T121)**, the only story that reads it.
  - **MVP is US1 + US2**, not US1 alone.
- Carried over from research.md and still open: the spec's departures from the PRD are unconfirmed by the PM and the embedding maintainer; these tasks implement the spec as written. `.specify/memory/constitution.md` is still the unfilled template, so the gates used are those in plan.md.
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
- Decisions made during implementation, since nobody was available to ask:
  - **Four migrations instead of three**: the concurrent index on `topic_embeds.embeddable_host_id` is in its own migration, as the migration skill requires for `disable_ddl_transaction!`.
  - **`code` and `key` are filtered from logs as exact-name patterns**, so unrelated parameters that merely contain those words keep being logged.
  - **The page origin is matched to the host by authority (domain and port)**, because an `Origin` header has no path; `embed_url` still goes through `EmbeddableHost.record_for_url`, allowed paths included.
  - **The re-render POST carries `host_origin` next to `embed_session`**, validated against the session's host, so the iframe keeps a concrete target origin after a comment is posted.
  - **The comment endpoint also accepts `typing_duration_msecs` and `composer_open_duration_msecs`**, so the existing first-post checks judge embed comments like any other post. Without them a new reader's first comment is queued.
  - **`discourse-embed-sign-in` carries `signInUrl`**, taken from the host's setting; the page uses it only when no `onSignIn` is set and it is an `http`/`https` address.
  - **Silenced accounts are reported as `not_allowed`**; token-created accounts get no registration IP, and screened IP addresses are still refused.
  - **Hand-off is refused for accounts with a developer email**, as it is for staff and accounts with a second factor.
  - **Merging accounts resets moved reader links to pending** (and drops them when the target is staff or already linked to the host), so a merge can never sign a host's reader in to a different person's account unconfirmed.
  - **`embed_conversations_enabled` reaches the client only through the admin embedding payload.** The account preferences panel therefore asks `GET /embed-links/pending.json` and treats a 404 as "nothing to show".
  - **Team-postable categories** are those the team's group, `everyone` or `logged_in_users` can post in.
  - **Team and intranet parameters sent to the admin endpoint are ignored while the feature is off.**
  - **Team moderation needed four touches outside the files T093–T096 name**: `PostDestroyer` (a team member's delete of someone else's comment is a real delete, and recover works), `PostsController#find_post_using` (a deleted comment can be found for recovery), `TopicView` and `can_see_deleted_posts?` (deleted comments are shown), and `TopicViewDetailsSerializer` (`can_close_topic` comes from the guardian, so the topic menu offers Close). The pin dialog still offers "pin globally" to a team member; the server refuses it.
  - **T097 changed no serializer**: email and IP address in the reviewable payloads were already limited to staff (`can_check_emails?`, `can_see_ip?`), and `raw_email` to `view_raw_email_allowed_groups`. T090 asserts the result.
  - **Reader controls in the iframe are set up at DOM ready** and the root element gets `data-embed-ready`, so a click cannot land before the handlers exist.
  - **A system spec for team moderation was added** (`spec/system/embed_host_team_moderation_spec.rb`) beyond the listed tasks, because the review queue and topic menu for a non-staff team member were otherwise untested in a browser.
- Not done, or done differently:
  - **T128 was not done.** No by-hand walkthrough on a development server took place. In a real browser against a running forum and a second origin, the system specs cover scenarios 1, 7, 8, 10, 11 and 14 and setup step 4; scenarios 2–6, 9, 12, 13, 15 and 16 are covered at request, service or job level only.
  - **T032**: one account and one link is asserted for repeated sequential use, not for two requests racing through the mutexes.
  - **T099**: the 5 MB cap is asserted through the `too_large` result with the limit stubbed down; the stub delivers the body in one chunk, so stopping mid-stream is not shown.
  - **T090**: the reader-facing notice is asserted for a comment hidden by a team member. Deleting a flagged comment as a team member sends no notice at all, because deletion notices are sent for staff actors only (existing behaviour, unchanged).
  - **T127**: the quickstart's `bin/qunit --filter "embed-host"` matches no module name (the modules are `EmbedHost | …`); the tests were run by path, `bin/qunit frontend/discourse/tests/integration/components/embed-host`. Two examples of the pre-existing `spec/system/reviewables_spec.rb` fail in the container used here because they start a second browser that cannot bind its debugging port; they were not run successfully.
  - **`topic_embeds.topic_id` has no index** and data-model.md adds none. The per-topic lookups added here (team moderation check, reviewable team group, members-only teaser) filter on it; worth an index if `topic_embeds` is large.
  - `db/structure.sql` is not tracked in this repository; model annotations were checked against the migrated schema by hand.
