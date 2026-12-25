---

description: "Task list for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: plan.md, spec.md, research.md (R1-R15), data-model.md, contracts/ (reader-token.md, embed-endpoints.md, host-team-endpoints.md), quickstart.md

**Tests**: Included. The spec's success criteria require acceptance testing (SC-006, SC-007, SC-009, SC-010), and plan.md and quickstart.md list the RSpec/QUnit suites. Test tasks come before implementation in each story and should fail first. Follow `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1-US8)
- Data-model citations use the form `data-model.md` `table.column`; the canonical constraint lives there and is not repeated here.

## Path Conventions

Single Rails + Ember repository (see plan.md "Source Code"): `app/`, `lib/`, `db/migrate/`, `config/`, `public/javascripts/`, `frontend/discourse/`, `spec/`, `docs/`.

## Repository guardrails (apply to every task)

- Do NOT touch the JSON:API Kit or `lib/service.rb` / `lib/service/` (see `CODEOWNERS`, plan.md Constitution Check). Author services with the existing `Service::Base` API only, per `.skills/discourse-service-authoring`.
- Migrations: follow `.skills/discourse-migration`. Site settings: follow `.skills/discourse-site-settings`. Frontend: `.skills/discourse-frontend-conventions`, `.skills/discourse-writing-typescript`, FormKit, ui-kit, BEM. Strings are translatable, sentence case.
- Run `bin/lint --fix <changed files>` once at the end of each story phase.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm dependencies and add the configuration surface.

- [X] T001 Confirm the `jwt` gem is bundled and loadable (`Gemfile`, `Gemfile.lock`); if it is not a direct dependency, record the finding in `specs/001-embedded-conversations/research.md` R1 and add it to `Gemfile` only if absent (research.md "Primary Dependencies" note)
- [X] T002 Add the four admin-only settings (`embed_conversations_enabled`, `embed_reader_token_max_age_hours`, `embed_feed_poll_minutes`, `embed_comment_box_min_trust_level`) to `config/site_settings.yml` in area `embedding`, citing `data-model.md` "Site settings" for defaults and bounds
- [X] T003 [P] Add setting descriptions (server) and the initial feature strings in `config/locales/server.en.yml` and `config/locales/client.en.yml`
- [X] T004 [P] Add the key secret parameters (`secret`, `encrypted_secret`, `token`, `X-Embed-Reader-Token`, `X-Embed-Reader-Session`) to filtered parameters/log redaction in `config/initializers/filter_parameter_logging.rb` (research.md R2)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, fabricators and shared libraries that every story needs.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Write migration adding columns to `embeddable_hosts` in `db/migrate/<ts>_add_conversation_columns_to_embeddable_hosts.rb`, implementing `data-model.md` `embeddable_hosts.team_group_id`, `embeddable_hosts.commenting_enabled`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url`, `embeddable_hosts.intranet` and `embeddable_hosts.last_feed_checked_at`
- [X] T006 Write migration creating `embeddable_host_keys` in `db/migrate/<ts>_create_embeddable_host_keys.rb`, implementing `data-model.md` `embeddable_host_keys.status`, `embeddable_host_keys.encrypted_secret`, `embeddable_host_keys.secret_fingerprint` and `embeddable_host_keys.retire_at` (includes the partial unique index for one current key per host)
- [X] T007 Write migration creating `embed_reader_links` in `db/migrate/<ts>_create_embed_reader_links.rb`, implementing `data-model.md` `embed_reader_links.reader_id`, `embed_reader_links.user_id`, `embed_reader_links.last_avatar_url` and `embed_reader_links.last_seen_at` with the listed indexes
- [X] T008 Write migration creating `embeddable_host_feed_checks` in `db/migrate/<ts>_create_embeddable_host_feed_checks.rb`, implementing `data-model.md` `embeddable_host_feed_checks.response_excerpt` plus its `http_status`, `entry_count`, `new_entry_count`, `error`, `checked_at` columns and the unique host index
- [X] T009 Write migration adding `topic_embeds.embeddable_host_id` in `db/migrate/<ts>_add_embeddable_host_id_to_topic_embeds.rb`, implementing `data-model.md` `topic_embeds.embeddable_host_id` (indexed, FK set null)
- [X] T010 Run the migrations and update the annotated schema comments on the models (`bin/rails db:migrate`; `db/schema` dump if the repo tracks it) — migrations could not be run here (no Ruby/Postgres), so `db/structure.sql` and the model annotations were updated by hand to match; regenerate with `bin/rails db:migrate` to confirm
- [X] T011 [P] Create `app/models/embeddable_host_key.rb` with status enum, `MessageEncryptor` secret handling (dedicated salt), fingerprint, and exclusion of the secret from `inspect`/serializers per `data-model.md` `embeddable_host_keys.encrypted_secret` and `embeddable_host_keys.secret_fingerprint`; add `spec/fabricators/embeddable_host_key_fabricator.rb`
- [X] T012 [P] Create `app/models/embed_reader_link.rb` (associations, uniqueness per `data-model.md` `embed_reader_links.reader_id`) and `spec/fabricators/embed_reader_link_fabricator.rb`
- [X] T013 [P] Create `app/models/embeddable_host_feed_check.rb`, truncating on write per `data-model.md` `embeddable_host_feed_checks.response_excerpt`, and its fabricator in `spec/fabricators/embeddable_host_feed_check_fabricator.rb`
- [X] T014 Extend `app/models/embeddable_host.rb`: associations from `data-model.md` Relationships; validations for `data-model.md` `embeddable_hosts.team_group_id` (not automatic, not self-join), `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url` (host equals the host's domain), `embeddable_hosts.commenting_enabled` (requires a current key); `current_key`/`previous_key` helpers that lazily drop retired previous keys
- [X] T015 [P] Extend `app/models/topic_embed.rb` with `belongs_to :embeddable_host` (optional), set `data-model.md` `topic_embeds.embeddable_host_id` on import, and add a lazy backfill via `EmbeddableHost.record_for_url`
- [X] T016 [P] Model specs: `spec/models/embeddable_host_spec.rb` (validations, key helpers, team rules), `spec/models/embeddable_host_key_spec.rb`, `spec/models/embed_reader_link_spec.rb`, `spec/models/topic_embed_spec.rb` (host id set and backfill)
- [X] T017 [P] Add the `UserHistory` action types `embed_host_team_changed`, `embed_host_key_rotated`, `embed_host_key_retired`, `embed_host_settings_changed`, `embed_commenters_downloaded` in `app/models/user_history.rb`, with `StaffActionLogger` methods in `lib/staff_action_logger.rb` and strings in `config/locales/server.en.yml` (research.md R14; details never carry key material, FR-035)
- [X] T018 [P] Add rate limiter helpers for invalid-token and comment attempts per IP/host/user in `lib/embed_readers/rate_limits.rb` (research.md R12, FR-010)

**Checkpoint**: Schema, models and shared pieces ready; user stories can begin.

---

## Phase 3: User Story 1 - A signed-in host reader comments under an article (Priority: P1) 🎯 MVP

**Goal**: A host reader with a valid token comments under a host article as a linked or auto-created forum account; visitors get a Sign in to comment button.

**Independent Test**: With a host that has commenting on and a key (fabricated), load an article with a valid token for (a) an existing member's email, (b) an unknown email, (c) no token. Post in (a) and (b); confirm authorship, immediate visibility and the visitor view in (c).

### Tests for User Story 1 ⚠️ (write first, ensure they fail)

- [X] T019 [P] [US1] Token verifier spec (expired, malformed, wrong key, wrong host, over-long lifetime, future `iat`, `alg: none`, previous-key grace) in `spec/lib/embed_readers/token_verifier_spec.rb`
- [X] T020 [P] [US1] Linker spec (existing email, new account, name/email change keeps link, staff/suspended/inactive refusal, blocked domain, username derivation, deleted user relink, concurrent first use) in `spec/lib/embed_readers/linker_spec.rb`
- [X] T021 [P] [US1] Request spec for `POST /embed/session`, `POST/PUT/DELETE /embed/comments`, and `GET /embed/comments` comment box / sign-in button (contracts/embed-endpoints.md), including rate limits, trust level minimum, silenced users, closed topics, wrong-host article, commenting turned off between load and submit, wrong referer domain, feature off, in `spec/requests/embed_controller_spec.rb`
- [X] T022 [P] [US1] Avatar job spec (create/changed URL, custom avatar preserved, failure swallowed, private address skipped) in `spec/jobs/fetch_embed_reader_avatar_spec.rb`

### Implementation for User Story 1

- [X] T023 [P] [US1] Implement `EmbedReaders::TokenVerifier` (HS256 pinned, claims, `kid`, 60 s skew, lifetime cap from `embed_reader_token_max_age_hours`, host claim check) in `lib/embed_readers/token_verifier.rb` (research.md R1, contracts/reader-token.md)
- [X] T024 [P] [US1] Implement the embed session credential (signed with the server secret, user id + host id + token `exp`, never outlives `exp`) in `lib/embed_readers/session_credential.rb` (research.md R3, FR-023)
- [X] T025 [US1] Implement `EmbedReaders::Linker` with advisory lock, email match, account creation at lowest trust level honouring email/username rules, and staff/suspended/inactive guards in `lib/embed_readers/linker.rb`, updating `data-model.md` `embed_reader_links.last_seen_at` on each use (research.md R4; depends on T023)
- [X] T026 [P] [US1] Implement `FetchEmbedReaderAvatar` using the `FinalDestination`-protected `UserAvatar` import and tracking `data-model.md` `embed_reader_links.last_avatar_url` in `app/jobs/regular/fetch_embed_reader_avatar.rb` (research.md R10)
- [X] T027 [US1] Implement `EmbedReaders::Identity` (resolve token/session to a linked user + eligibility reason, referer-host match) with a `require_embed_reader!` controller concern in `lib/embed_readers/identity.rb` and `app/controllers/concerns/embed_reader_authentication.rb` (depends on T023-T025)
- [X] T028 [US1] Add `POST /embed/session` to `app/controllers/embed_controller.rb` and routes in `config/routes.rb` (depends on T027)
- [X] T029 [US1] Add `POST/PUT/DELETE /embed/comments` to `app/controllers/embed_controller.rb` using `NewPostManager` with the permission-only guardian bypass, `PostRevisor` and `PostDestroyer`, returning the refreshed list HTML in the same response (research.md R7; FR-011 to FR-015; depends on T027)
- [X] T030 [US1] Update `app/views/embed/comments.html.erb` (and partials under `app/views/embed/`) to render the comment box labelled with the username, the disabled-reason message, and the **Sign in to comment** button using the host's `data-model.md` `embeddable_hosts.sign_in_url`
- [X] T031 [US1] Update `public/javascripts/embed.js` to receive the token by `postMessage`, forward `X-Embed-Reader-Token`/`X-Embed-Reader-Session`, submit comments, redraw the returned list, and call the host's sign-in callback when provided (contracts/reader-token.md Delivery; FR-007)
- [X] T032 [US1] Apply reader-specific cache headers (`private, no-store`, `Vary`) for requests carrying a token or session in `app/controllers/embed_controller.rb`; token-less public requests keep the 1-minute shared cache (research.md R6)
- [X] T033 [P] [US1] Add embed-view strings (comment box label, reasons, sign-in button) to `config/locales/server.en.yml` and wire the invalid-token rate limits from T018 into the controller
- [X] T034 [US1] System spec for the embed comment flow with a page object in `spec/system/embed_comments_spec.rb` and `spec/system/page_objects/pages/embed_comments.rb`

**Checkpoint**: US1 works end to end and is testable on its own.

---

## Phase 4: User Story 2 - Members-only articles keep members-only comments (Priority: P1)

**Goal**: Restricted-category articles show only count and teaser to anyone who cannot read the category, with no shared caching of restricted views.

**Independent Test**: Load a restricted-category article as a visitor, an allowed reader, and a non-allowed reader; change group membership and reload.

### Tests for User Story 2 ⚠️

- [X] T035 [P] [US2] Request specs in `spec/requests/embed_controller_spec.rb` (restricted section): audiences see count/teaser vs full list, group change applies on next load, no comment text/authors/excerpts in teaser, `Cache-Control: private, no-store` plus `Vary`, direct post to an unreadable category refused (403)
- [X] T036 [P] [US2] Cache isolation spec that requests the same restricted article as different audiences in sequence and asserts no cross-audience body, in `spec/requests/embed_cache_isolation_spec.rb` (SC-006)

### Implementation for User Story 2

- [X] T037 [US2] Implement the per-request audience decision (can the identity read the topic's category) in `app/controllers/embed_controller.rb` and a view helper, rendering the count and teaser view in `app/views/embed/_restricted_teaser.html.erb` (FR-016, FR-017)
- [X] T038 [US2] Make cache header selection depend on that decision (restricted → `private, no-store` even for teaser-only responses) in `app/controllers/embed_controller.rb` (FR-018, research.md R6)
- [X] T039 [US2] Enforce category read access on `POST/PUT/DELETE /embed/comments` (reuse the Guardian check; FR-013, US2-5) in `app/controllers/embed_controller.rb`
- [X] T040 [P] [US2] Add teaser strings ("Members can join this conversation", count pluralization) to `config/locales/server.en.yml`

**Checkpoint**: US1 and US2 both work; the release-blocking leak is closed.

---

## Phase 5: User Story 3 - A host team sets up and runs its own host (Priority: P2)

**Goal**: Team members manage key, commenting, sign-in URL, feed URL and category from a host page without an admin; admins name teams in Admin > Embedding.

**Independent Test**: As an admin create a host and name a team; as a non-staff team member perform every host-page action; as a non-member confirm none is available.

### Tests for User Story 3 ⚠️

- [X] T041 [P] [US3] Service specs for generate/rotate/retire key and host update (URL validation, category restricted to `can_create_topic_on_category?`, intranet admin-only, logging without secrets) in `spec/services/embeddable_host/rotate_key_spec.rb`, `retire_key_spec.rb`, `update_spec.rb`
- [X] T042 [P] [US3] Request specs for `EmbeddingHostsController` (index, show, update, key, retire previous; non-member gets 404; removed member loses access immediately; no email/IP/key material in responses) in `spec/requests/embedding_hosts_controller_spec.rb`
- [X] T043 [P] [US3] Request spec updates for Admin team group and intranet params in `spec/requests/admin/embeddable_hosts_controller_spec.rb`
- [X] T044 [P] [US3] Guardian spec for `can_manage_embeddable_host?` in `spec/lib/guardian/embed_host_guardian_spec.rb`
- [X] T045 [P] [US3] QUnit type/unit test for the embedding admin model fields in `frontend/discourse/tests/unit/models/embedding-test.js`
- [X] T046 [P] [US3] System spec for host page setup and user-menu entry with page object in `spec/system/embedding_host_page_spec.rb` and `spec/system/page_objects/pages/embedding_host.rb`

### Implementation for User Story 3

- [X] T047 [P] [US3] Create `Guardian::EmbedHostGuardian#can_manage_embeddable_host?` (admin or live member of `data-model.md` `embeddable_hosts.team_group_id`, feature enabled) in `lib/guardian/embed_host_guardian.rb` and include it in `lib/guardian.rb`
- [X] T048 [P] [US3] Service `EmbeddableHost::RotateKey` (generate or rotate; previous key valid 1 hour per `data-model.md` `embeddable_host_keys.retire_at`; secret returned once; logs `embed_host_key_rotated`) in `app/services/embeddable_host/rotate_key.rb`
- [X] T049 [P] [US3] Service `EmbeddableHost::RetireKey` (retire previous now; logs `embed_host_key_retired`) in `app/services/embeddable_host/retire_key.rb`
- [X] T050 [US3] Service `EmbeddableHost::Update` (team-editable fields `data-model.md` `embeddable_hosts.commenting_enabled`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url` and `category_id`; admin-only `data-model.md` `embeddable_hosts.intranet` and `embeddable_hosts.team_group_id`; logs `embed_host_settings_changed` and `embed_host_team_changed` with field names only) in `app/services/embeddable_host/update.rb`
- [X] T051 [P] [US3] Scheduled sweep `app/jobs/scheduled/retire_embeddable_host_keys.rb` that deletes previous keys past `data-model.md` `embeddable_host_keys.retire_at`
- [X] T052 [P] [US3] Serializers `app/serializers/embedding_host_serializer.rb` (settings, fingerprint, retire time, read-only intranet) and `embedding_host_summary_serializer.rb`; no email/IP/secret
- [X] T053 [US3] `EmbeddingHostsController` (`index`, `show`, `update`, `key`, `retire_previous_key`) with 404 for unauthorised, per contracts/host-team-endpoints.md, plus routes in `config/routes.rb` (depends on T047-T052)
- [X] T054 [US3] Extend `Admin::EmbeddableHostsController` and `app/serializers/embedding_serializer.rb`/host serializer with `team_group_id`, `team_group_name`, `intranet`, `commenting_enabled` (contracts/host-team-endpoints.md Admin side; FR-019, FR-024)
- [X] T055 [US3] Expose the user's team hosts for the user menu in `app/serializers/current_user_serializer.rb` (empty for non-members)
- [X] T056 [P] [US3] Update `frontend/discourse/admin/models/embedding.ts` and its type test for the new serializer fields (CLAUDE.md "Model types follow the server")
- [X] T057 [P] [US3] Add team group picker and Intranet toggle to `frontend/discourse/admin/components/admin-embedding-host-form.gjs` (FormKit; group choices exclude automatic and self-join groups)
- [X] T058 [P] [US3] User-menu **Embedding** entry in `frontend/discourse/app/lib/user-menu/embedding-items.js` registered with the user menu, shown only when the user has team hosts
- [X] T059 [US3] Host page route `frontend/discourse/app/routes/embedding-host.js`, route registration, and template/components under `frontend/discourse/app/components/embedding/` (key panel with show-once secret, commenting toggle, URLs, category picker, read-only intranet state) using FormKit and ui-kit with BEM styles in `frontend/discourse/app/stylesheets/` (or the repo's current stylesheet location)
- [X] T060 [P] [US3] Client strings in `config/locales/client.en.yml` for the host page and user menu

**Checkpoint**: Team setup works without admin help; admin controls remain.

---

## Phase 6: User Story 4 - Open full discussion continues on the forum, signed in (Priority: P2)

**Goal**: One click opens the topic on the forum signed in as the linked account, with safeguards for staff, suspended and two-factor accounts.

**Independent Test**: With a valid token for a linked ordinary member, trigger the handoff and land signed in; repeat for staff, suspended and 2FA accounts and an expired token.

### Tests for User Story 4 ⚠️

- [X] T061 [P] [US4] Request specs for `POST /embed/handoff` and `GET /embed/continue/:code` (ordinary success, staff/suspended/inactive/2FA ineligible → plain topic URL, invalid or expired token, single use, 60 s expiry, session credential alone rejected) in `spec/requests/embed_handoff_spec.rb`

### Implementation for User Story 4

- [X] T062 [US4] Add `POST /embed/handoff` to `app/controllers/embed_controller.rb` requiring a currently valid token, storing the single-use code in Redis, and incrementing the per-host/day handoff counter used by reporting (research.md R11; `data-model.md` Reporting events)
- [X] T063 [US4] Create `app/controllers/embed_continue_controller.rb` (`show` consumes code, `log_on_user`, redirects to the topic; 404 otherwise) and its route in `config/routes.rb`
- [X] T064 [US4] Add **Open full discussion** (new tab) to `app/views/embed/comments.html.erb` and `public/javascripts/embed.js`, with visitor fallback to the topic URL

**Checkpoint**: Handoff works and refuses ineligible accounts.

---

## Phase 7: User Story 5 - Host team moderates comments under its own articles (Priority: P2)

**Goal**: Team members hide, delete, close, pin, unlist and handle flags for their host's articles only, never for other topics in the same category.

**Independent Test**: As a non-staff team member, moderate a host article and its flags; the same actions are refused on a same-category non-host topic.

### Tests for User Story 5 ⚠️

- [X] T065 [P] [US5] Guardian specs for `is_host_team_moderator_for_topic?` and the wired moderation predicates, including same-category non-host topic refusal, host category change, host deleted, team removed, and a team serving several hosts, in `spec/lib/guardian/embed_host_guardian_spec.rb`
- [X] T066 [P] [US5] Reviewable visibility specs (`Reviewable.viewable_by` and `can_see_review_queue?` include only host-article flags for team members) in `spec/models/reviewable_spec.rb`
- [X] T067 [P] [US5] Request specs for moderation actions by a team member, staff action log entries, and absence of email/IP in reviewable and topic JSON for team members, in `spec/requests/embed_host_moderation_spec.rb`

### Implementation for User Story 5

- [X] T068 [US5] Add `is_host_team_moderator_for_topic?` to `lib/guardian/embed_host_guardian.rb` using `topic_embeds.embeddable_host_id` and live group membership (research.md R5; FR-025, FR-026)
- [X] T069 [US5] Wire it into the group-moderator predicates in `lib/guardian.rb`, `lib/guardian/topic_guardian.rb`, `lib/guardian/post_guardian.rb` (`can_perform_action_available_to_group_moderators?`, `can_review_topic?`, `can_moderate_topic?` and post hide/delete/see-flags checks) without altering `category_moderation_groups`
- [X] T070 [US5] Add the host-article OR-clause to `Reviewable.viewable_by` and `can_see_review_queue?` in `app/models/reviewable.rb` and `lib/guardian.rb` (joining `reviewables.topic_id → topic_embeds → embeddable_hosts.team_group_id`)
- [X] T071 [US5] Ensure moderation notices to readers say "the moderators" and that team-facing serializers (reviewable, flagged post, user card) omit email and IP (FR-028, FR-029) in `app/serializers/` as needed and `config/locales/server.en.yml`

**Checkpoint**: Team moderation is scoped to host articles.

---

## Phase 8: User Story 6 - New articles get their topics automatically from a feed (Priority: P2)

**Goal**: Feed polling creates and updates article topics for each host and exposes status on the host page.

**Independent Test**: Point a host at a feed with new, changed and foreign-domain entries; after one cycle verify topics, updates, rejections and the status panel; break the feed and verify the failure status.

### Tests for User Story 6 ⚠️

- [X] T072 [P] [US6] Parser specs for RSS 2.0, Atom 1.0 and sitemap `lastmod` with fixtures in `spec/lib/embed_feed/parser_spec.rb` and `spec/fixtures/embed_feed/`
- [X] T073 [P] [US6] Fetcher specs (5 MB cap, redirect validation per hop, private address refused, timeout/error status) in `spec/lib/embed_feed/fetcher_spec.rb`
- [X] T074 [P] [US6] Importer and job specs (new entries create topics, foreign-domain entries ignored, changed entries update the first post, 100-entry cap, no pagination backfill, status stored and excerpt truncated, due-ness by `embed_feed_poll_minutes`, feature off) in `spec/lib/embed_feed/importer_spec.rb` and `spec/jobs/poll_embeddable_host_feeds_spec.rb`

### Implementation for User Story 6

- [X] T075 [P] [US6] Implement `EmbedFeed::Fetcher` on `FinalDestination` with streaming size cap and `FinalDestination.new(url).validate_uri` on each hop in `lib/embed_feed/fetcher.rb` (research.md R8; FR-030)
- [X] T076 [P] [US6] Implement `EmbedFeed::Parser` (RSS, Atom, sitemap) with Nokogiri in `lib/embed_feed/parser.rb`
- [X] T077 [US6] Implement `EmbedFeed::Importer` using `EmbeddableHost.record_for_url` and `TopicEmbed.import_remote`/`import`, change detection, new-entry cap, and persisting the result to `data-model.md` `embeddable_host_feed_checks.response_excerpt` and `embeddable_hosts.last_feed_checked_at` in `lib/embed_feed/importer.rb` (depends on T075, T076)
- [X] T078 [P] [US6] Create `app/jobs/scheduled/poll_embeddable_host_feeds.rb` (every 5 minutes, enqueues due hosts) and `app/jobs/regular/poll_embeddable_host_feed.rb`
- [X] T079 [US6] Add the optional "check now" action (`POST /embedding/hosts/:id/feed/check`, rate limited, 204) to `app/controllers/embedding_hosts_controller.rb` and routes, and expose the feed check in `embedding_host_serializer.rb` (sanitized excerpt; team and admins only)
- [X] T080 [P] [US6] Feed status panel and feed URL field in `frontend/discourse/app/components/embedding/feed-status.gjs`, included in the host page, with strings in `config/locales/client.en.yml`

**Checkpoint**: Feed-driven topics and visible status work.

---

## Phase 9: User Story 7 - Intranet host (Priority: P3)

**Goal**: An admin-enabled Intranet host may reach private addresses of its own exact hostname only.

**Independent Test**: With one intranet and one normal host pointing at a private feed, only the intranet host works, and it cannot reach any other private name.

### Tests for User Story 7 ⚠️

- [X] T081 [P] [US7] SSRF detector specs for `with_allowed_hosts` (exact host only, no subdomains/wildcards, block-scoped and thread-local, redirects and images to other private names refused) in `spec/lib/final_destination/ssrf_detector_spec.rb`
- [X] T082 [P] [US7] Spec for feed, import and `PullHotlinkedImages` honouring the intranet flag and for the admin-only change policy in `spec/lib/embed_feed/intranet_spec.rb` and `spec/services/embeddable_host/update_spec.rb`

### Implementation for User Story 7

- [X] T083 [US7] Add `FinalDestination::SSRFDetector.with_allowed_hosts(hostnames) { ... }` consulted from `host_bypasses_checks?` in `lib/final_destination/ssrf_detector.rb` (research.md R9; small, opt-in)
- [X] T084 [US7] Wrap `EmbedFeed::Fetcher` and `TopicEmbed.import_remote` fetches for hosts with `data-model.md` `embeddable_hosts.intranet` in the allowance for the host's own hostname only, in `lib/embed_feed/fetcher.rb` and `app/models/topic_embed.rb`
- [X] T085 [US7] Apply the same allowance in `app/jobs/regular/pull_hotlinked_images.rb` by resolving the post's topic embed host
- [X] T086 [US7] Enforce the admin-only `intranet` change in `app/services/embeddable_host/update.rb` and show the state read-only to team members in the host page component under `frontend/discourse/app/components/embedding/`

**Checkpoint**: Intranet access is limited to one exact hostname per host.

---

## Phase 10: User Story 8 - Host reporting and commenter list (Priority: P3)

**Goal**: Host page shows comments per article, active commenters and the dashboard; team members download a privacy-safe CSV.

**Independent Test**: Post comments from several readers across two periods; verify counts, CSV contents and the absence of email/IP.

### Tests for User Story 8 ⚠️

- [X] T087 [P] [US8] Service spec for `EmbeddableHost::ExportCommenters` (columns, period filter, one row per reader, no email/IP, staff action log entry, non-team denied) in `spec/services/embeddable_host/export_commenters_spec.rb`
- [X] T088 [P] [US8] Request specs for `GET /embedding/hosts/:id/report` and `commenters.csv` in `spec/requests/embedding_hosts_controller_spec.rb`

### Implementation for User Story 8

- [X] T089 [P] [US8] Report query object (comments per article, active commenters in 30 days from posts joined through `topic_embeds`, readers signed in from `data-model.md` `embed_reader_links.last_seen_at`, continued-on-forum from the Redis counters, short-lived cache) in `lib/embed_readers/report.rb`
- [X] T090 [P] [US8] Service `EmbeddableHost::ExportCommenters` producing the CSV with public fields only and logging `embed_commenters_downloaded` in `app/services/embeddable_host/export_commenters.rb`
- [X] T091 [US8] Add `report` and `commenters` (CSV) actions to `app/controllers/embedding_hosts_controller.rb` and routes (depends on T089, T090)
- [X] T092 [P] [US8] Reporting section and CSV download controls in `frontend/discourse/app/components/embedding/reporting.gjs` with client strings in `config/locales/client.en.yml`

**Checkpoint**: All user stories complete.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T093 [P] Developer guide page with Node, PHP and Python reader token samples under `docs/developer-guides/docs/` (FR-038, research.md R15), linking to `specs/001-embedded-conversations/contracts/reader-token.md`
- [X] T094 [P] Admin notice at GA when hosts exist and none has a team, in `app/services/admin_notices/` with strings in `config/locales/server.en.yml` (FR-037)
- [X] T095 Privacy sweep spec asserting no email or IP in host page, report, CSV and review content for team members (SC-007) in `spec/requests/embed_privacy_spec.rb`
- [ ] T096 Performance check: p95 render under 300 ms and one full public render per article per minute under load (SC-004); record results in `specs/001-embedded-conversations/quickstart.md` — NOT DONE: needs a running server and load tooling, which this environment lacks
- [ ] T097 Run the full quickstart validation (`specs/001-embedded-conversations/quickstart.md` steps 1-7 and the automated commands) — NOT DONE: no Ruby, Postgres, Redis or node_modules here, so no spec or QUnit test has been run
- [ ] T098 Run `bin/lint --fix` on all changed files and confirm no file under the JSON:API Kit paths or `lib/service*` changed (`git diff --stat`) — PARTLY DONE: no JSON:API Kit or `lib/service*` file changed (checked with `git status`); `bin/lint --fix` could not run (no Ruby/node_modules)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks all stories.
- **US1 (3)** and **US2 (4)** are both P1; US2 builds on the US1 embed controller and view changes (T028-T032), so run US1 first.
- **US3 (5)**: depends on Foundational only; independent of US1 for its own tests (uses fabricated keys), but is useful only with US1.
- **US4 (6)**: depends on US1 (identity, linker, token verifier).
- **US5 (7)**: depends on Foundational (`topic_embeds.embeddable_host_id`); independent of US1.
- **US6 (8)**: depends on Foundational; the host page status panel (T079, T080) depends on US3 (T053, T059).
- **US7 (9)**: depends on US6 fetcher and importer.
- **US8 (10)**: depends on US3 (controller, host page) and US1 (reader links); the handoff counter comes from US4.
- **Polish (11)**: after the desired stories.

### Within Each Story

Tests first (they must fail), then libraries/services, then controllers and routes, then views and frontend.

### Parallel Opportunities

- Foundational: T011, T012, T013, T015, T017, T018 in parallel after migrations (T005-T010).
- US1: T019-T022 together; T023, T024, T026 together.
- US3: T041-T046 together; T047-T049, T051, T052 together; T056-T058, T060 together.
- US5, US6 and US3 can be staffed in parallel once Foundational is done.
- US6 T072-T074 together; T075, T076 together.

## Parallel Example: User Story 1

```bash
Task: "Token verifier spec in spec/lib/embed_readers/token_verifier_spec.rb"
Task: "Linker spec in spec/lib/embed_readers/linker_spec.rb"
Task: "Embed request spec in spec/requests/embed_controller_spec.rb"
Task: "Avatar job spec in spec/jobs/fetch_embed_reader_avatar_spec.rb"

Task: "TokenVerifier in lib/embed_readers/token_verifier.rb"
Task: "Session credential in lib/embed_readers/session_credential.rb"
Task: "FetchEmbedReaderAvatar in app/jobs/regular/fetch_embed_reader_avatar.rb"
```

## Implementation Strategy

### MVP First (US1, plus US2 before any release)

1. Phases 1-2, then Phase 3 (US1). Validate with the fabricated key and token.
2. Add Phase 4 (US2) immediately: it is a release blocker, so US1 must not ship to a site with restricted categories without it.
3. Stop and validate both P1 stories.

### Incremental Delivery

1. US3 (self-service setup) → demo to a design partner.
2. US4 and US5 (handoff, moderation) → beta.
3. US6 (feed), then US7 (Intranet, for Northwind), then US8 (reporting).
4. Polish, docs and GA notice.

## Notes

- Every constrained field in `data-model.md` is cited by an implementing task (T005-T009, T011-T015, T025-T026, T050-T051, T062, T077, T084, T089).
- The constitution file is still the unfilled template; `CLAUDE.md` and `.skills/` act as the gates (plan.md).
- Commit after each task or logical group.
- Implementation note: the code and specs were written without being able to execute them (no Ruby, Postgres, Redis or node_modules in the implementation environment). T096-T098 stay open until someone runs the suites, `bin/lint --fix` and the load check.
