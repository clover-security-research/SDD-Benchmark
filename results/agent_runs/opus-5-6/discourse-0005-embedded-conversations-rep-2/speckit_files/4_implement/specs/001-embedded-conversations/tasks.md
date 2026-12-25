---

description: "Task list for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The spec does not ask for TDD, but plan.md sets a test strategy for each layer, `contracts/moderation-permissions.md` lists required tests, and quickstart.md names the suites.

**Organization**: Tasks are grouped by user story. User Story 2 comes before User Story 1: both are P1, and commenting is built on the private reading path (plan.md, Delivery Order). The two must be enabled together.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Different files and no dependency on an unfinished task in the same group
- **[Story]**: The user story in spec.md (US1–US7)
- *R1–R20* are decisions in research.md; *FR-n* are requirements in spec.md
- A citation such as data-model.md `embeddable_hosts.feed_url` points to the canonical rules for that field. The rules are not repeated here

## Conventions for every task

- Apply the seven Cross-Cutting Rules in plan.md. In particular, every new entry point checks `EmbeddableHost.conversations_enabled?`.
- Before starting, load the matching repository skill: `discourse-migration`, `discourse-service-authoring`, `discourse-site-settings`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-admin-ui`, `discourse-writing-typescript`.
- Each story starts with a task that adds its routes and strings, so that later tasks rarely touch `config/routes.rb` or the locale files. Only edit the `en` locale files.
- Add new examples to existing spec files. Do not edit the examples already there: they prove that behavior with the setting off is unchanged.
- Do not change the JSON:API Kit (`lib/json_api_kit/`, `app/controllers/json_api_kit/`) or the service framework. The new endpoints are ordinary Rails endpoints.

---

## Phase 1: Setup

**Purpose**: Dependency, settings and log filtering

- [X] T001 Add `jwt` as a direct dependency in `Gemfile` and update `Gemfile.lock`, keeping the locked version 3.3.1
- [X] T002 Add the six settings from the Site settings table in data-model.md to `config/site_settings.yml` (area `embedding`), with descriptions in `config/locales/server.en.yml`. Use a plain boolean for `embedded_conversations_enabled`, not the upcoming-changes framework (R18)
- [X] T003 [P] Add the operator setting `allow_embed_intranet_hosts` (default true) to `config/global_settings.yml`, with a comment on its purpose (R14)
- [X] T004 [P] Add `feed_url` to `config/initializers/filter_parameter_logging.rb` (R20), and check that the existing `token` and `secret` entries cover every new parameter that carries a secret

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, article ownership, token and session handling, and safe fetching

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema

- [X] T005 Generate a migration in `db/migrate/` adding the new `embeddable_hosts` columns and the `team_group_id` index, following data-model.md `embeddable_hosts.team_group_id`, `embeddable_hosts.commenting_enabled`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url`, `embeddable_hosts.intranet_host_names`, `embeddable_hosts.intranet_enabled`, `embeddable_hosts.access_epoch` and `embeddable_hosts.key_rotation_advised_at`
- [X] T006 Generate two migrations in `db/migrate/`: one adding the column in data-model.md `topic_embeds.embeddable_host_id`, and one creating its `(embeddable_host_id, topic_id)` index concurrently with `disable_ddl_transaction!`
- [X] T007 Generate a migration in `db/migrate/` creating `embeddable_host_keys`, `embeddable_host_reader_links`, `embeddable_host_feed_checks` and `embeddable_host_feed_entries`, with the columns, defaults, and unique and partial indexes in the New tables section of data-model.md
- [X] T008 Run the migrations for development and test (quickstart.md, Prerequisites) and commit the regenerated `db/structure.sql` (depends on T005, T006, T007)

### Tests for the foundation

- [X] T009 Add fabricators for keys, reader links, feed checks and feed entries in `spec/fabricators/embeddable_host_key_fabricator.rb`, `spec/fabricators/embeddable_host_reader_link_fabricator.rb`, `spec/fabricators/embeddable_host_feed_check_fabricator.rb` and `spec/fabricators/embeddable_host_feed_entry_fabricator.rb`, and a helper that signs reader tokens in `spec/support/embed_reader_token_helper.rb`
- [X] T010 [P] Write model specs in `spec/models/embeddable_host_key_spec.rb` and `spec/models/embeddable_host_reader_link_spec.rb`: encryption round trip, secret absent from `inspect` and JSON, one current key, undecryptable key, and each condition under "When a link may be used" in data-model.md
- [X] T011 [P] Add ownership examples to `spec/models/embeddable_host_spec.rb` and `spec/models/topic_embed_spec.rb`: id order for overlapping hosts, two sections on one domain, case-insensitive rules, clearing on host create, rule change and delete, and host deletion as described in data-model.md, Rules that span records
- [X] T012 [P] Write `spec/jobs/assign_embed_articles_spec.rb` and `spec/jobs/backfill_embed_article_hosts_spec.rb`, including running twice and embeds that match no host
- [X] T013 [P] Write `spec/lib/embed_conversations/reader_token_spec.rb` covering every acceptance rule in contracts/reader-token.md, including `alg: none`, other algorithms, another host's key, tokens over 4 KB, and a previous key at 59 and 61 minutes
- [X] T014 [P] Write `spec/lib/embed_conversations/reader_session_spec.rb`: expiry, raised `access_epoch`, deleted host, unusable link, staff, suspended, deactivated and unapproved accounts, and no plain secret, email or token in Redis
- [X] T015 [P] Write `spec/lib/embed_conversations/article_spec.rb`: lookup by address and by topic id, assigning an unassigned record on first use, and no result for deleted topics, private messages and topics with no owner
- [X] T016 [P] Add `internal_hosts:` examples to `spec/lib/final_destination_spec.rb`, `spec/lib/final_destination/http_spec.rb` and `spec/lib/final_destination/ssrf_detector_spec.rb`, and write `spec/lib/embed_conversations/fetch_policy_spec.rb`: redirect to an internal address, rebinding, every never-allowed range in R14 even for an approved name, another host's approved name, and unchanged behavior without the option

### Models and article ownership

- [X] T017 [P] Create `app/models/embeddable_host_key.rb`, encrypting the secret as described in R3 and following data-model.md `embeddable_host_keys.embeddable_host_id`, `embeddable_host_keys.encrypted_secret`, `embeddable_host_keys.created_by_id` and `embeddable_host_keys.expires_at`
- [X] T018 [P] Create `app/models/embeddable_host_reader_link.rb` with the state enum, transition methods and one `usable?` check, following data-model.md `embeddable_host_reader_links.embeddable_host_id`, `embeddable_host_reader_links.external_id`, `embeddable_host_reader_links.user_id`, `embeddable_host_reader_links.state`, `embeddable_host_reader_links.created_account`, `embeddable_host_reader_links.confirmed_at`, `embeddable_host_reader_links.confirmation_token_hash`, `embeddable_host_reader_links.confirmation_sent_at`, `embeddable_host_reader_links.avatar_url`, `embeddable_host_reader_links.avatar_upload_id`, `embeddable_host_reader_links.last_signed_in_at` and `embeddable_host_reader_links.last_continued_at`
- [X] T019 [P] Create `app/models/embeddable_host_feed_check.rb`, following data-model.md `embeddable_host_feed_checks.embeddable_host_id`, `embeddable_host_feed_checks.checked_at`, `embeddable_host_feed_checks.outcome`, `embeddable_host_feed_checks.response_status`, `embeddable_host_feed_checks.entry_count` and `embeddable_host_feed_checks.response_excerpt`
- [X] T020 [P] Create `app/models/embeddable_host_feed_entry.rb`, following data-model.md `embeddable_host_feed_entries.embeddable_host_id`, `embeddable_host_feed_entries.url_hash`, `embeddable_host_feed_entries.url`, `embeddable_host_feed_entries.fingerprint`, `embeddable_host_feed_entries.outcome`, `embeddable_host_feed_entries.attempts` and `embeddable_host_feed_entries.last_seen_at`
- [X] T021 Extend `app/models/embeddable_host.rb` with associations, `conversations_enabled?`, `sign_in_keys`, `owner_of(url)` (R5), clean-up on deletion, and validations for data-model.md `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url`, `embeddable_hosts.intranet_host_names` and `embeddable_hosts.intranet_enabled` (depends on T017, T018, T019, T020)
- [X] T022 Set data-model.md `topic_embeds.embeddable_host_id` from the embed address on save in `app/models/topic_embed.rb`, never from request input (depends on T021)
- [X] T023 Clear ownership in the same transaction when a host is created or deleted or its address or rules change, in `app/models/embeddable_host.rb`, and reassign it in `app/jobs/regular/assign_embed_articles.rb` (R5; depends on T022)
- [X] T024 Backfill existing records in batches in `app/jobs/onceoff/backfill_embed_article_hosts.rb` (depends on T022)

### Shared libraries

- [X] T025 Create `lib/embed_conversations/article.rb`, which turns an address or topic id into an article and its owning host (depends on T022)
- [X] T026 [P] Create `lib/embed_conversations/reader_token.rb`, verification only, with the algorithm pinned and a single failure result, following contracts/reader-token.md (depends on T001, T021)
- [X] T027 [P] Create `lib/embed_conversations/reader_session.rb`, backed by the reader session record in data-model.md (Redis records) and checked again on every use (depends on T021)
- [X] T028 Add the `internal_hosts:` option to `lib/final_destination.rb`, `lib/final_destination/http.rb`, `lib/final_destination/ssrf_detector.rb` and `lib/file_helper.rb`. It replaces the site-wide allowlist for that fetch and all its redirects, and never permits the ranges listed in R14
- [X] T029 Create `lib/embed_conversations/fetch_policy.rb` with a strict policy (feeds, feed articles, avatars) and an additive one (visit-triggered imports, first-post images), honoring `GlobalSetting.allow_embed_intranet_hosts` (R14; depends on T021, T028)

**Checkpoint**: The foundation specs pass, and the existing suites listed in quickstart.md pass without edits

---

## Phase 3: User Story 2 - Members-only articles keep members-only comments (Priority: P1)

**Goal**: Linked readers who can read the category see a restricted article's comments. Everyone else sees only the count and teaser.

**Independent Test**: Fabricate a host with a key and confirmed links. Load a restricted article as member, non-member and visitor within one minute, in every order, and check each view (quickstart.md, scenario 4).

### Tests for User Story 2

- [X] T030 [P] [US2] Add visitor examples to `spec/requests/embed_controller_spec.rb`: teaser with no title, link, name, avatar or topic id; identical 404 for unowned, private, deleted and missing topics; `ready` in `/embed/status`; `/embed/count` and `/embed/info` unchanged; everything unchanged with the setting off
- [X] T031 [P] [US2] Write `spec/lib/embed_conversations/thread_spec.rb`: count independent of the viewer, deleted and hidden posts excluded even for moderators, a new comment changes the fragment key, and restricted articles never use the shared fragment
- [X] T032 [P] [US2] Write `spec/services/embed_reader/sign_in_spec.rb` for readers with an existing link: recognized by host and id, not email; staff refused; unusable links refused
- [X] T033 [P] [US2] Write `spec/requests/embed_reader_controller_spec.rb` for the shell, session and thread endpoints in contracts/embed-http.md: 404 with the setting off, forum cookies and API keys ignored, `private, no-store`, another host's article, and group membership changes applied on the next load
- [X] T034 [P] [US2] Write `spec/integration/embed_reader_cache_isolation_spec.rb` with the anonymous cache enabled: member, non-member and visitor in all six orders within one minute

### Implementation for User Story 2

- [X] T035 [US2] Add the `/embed/reader`, `/embed/reader/session` and `/embed/reader/thread` routes to `config/routes.rb`, and the teaser, members-only, session and error strings to `config/locales/server.en.yml`
- [X] T036 [US2] Create `lib/embed_conversations/thread.rb` with visible comments, count and the cached fragment for unrestricted articles (R4, R6)
- [X] T037 [US2] Move the comment list from `app/views/embed/comments.html.erb` into `app/views/embed/_thread.html.erb` with unchanged output, and add `app/views/embed/_members_only.html.erb` (depends on T035)
- [X] T038 [US2] Update `app/controllers/embed_controller.rb`: with the feature on, render the teaser for restricted articles with the one-minute cache, give one 404 page for every other refusal, and add `ready` to `status`. Leave `@topic_view` unset for the teaser, because `app/views/layouts/embed.html.erb` prints its title (depends on T036, T037)
- [X] T039 [US2] Create `app/services/embed_reader/sign_in.rb` for readers with an existing usable link, issuing a session and updating `last_signed_in_at`. Until T058, readers without a link get `unavailable` (depends on T026, T027, T025)
- [X] T040 [US2] Create `app/controllers/embed_reader_controller.rb` with the shell, session and thread actions, session authentication by header only, the error format in contracts/embed-http.md, and the 60-a-minute IP limit on sessions (R8). Allow framing as `EmbedController` does, and skip the CSRF check and login redirect on these routes only (depends on T036, T039)
- [X] T041 [US2] Create `app/views/embed/reader.html.erb`, which says nothing about the topic, exposes the expected parent origin, and loads the reader script with `preload_script 'js/embed-reader'` (depends on T040)
- [X] T042 [P] [US2] Add `readerToken`, `setReaderToken`, the choice of page and the token messages to `public/javascripts/embed.js`, with the exact origin and source checks in contracts/embed-js.md. Both new options are ignored with `fullApp`
- [X] T043 [US2] Create `frontend/discourse/scripts/js/embed-reader.js`: request the token, exchange it, load the thread, handle `open`, `members_only` and `loading`, fall back to the visitor address when refused, and send a resize after each change. Files in this directory are served as separate classic scripts and cannot import each other (depends on T041)
- [X] T044 [US2] Make the loading page in `frontend/discourse/scripts/js/embed-application.js` move on when `/embed/status` returns `ready`
- [X] T045 [P] [US2] Style the teaser and reader states in `app/assets/stylesheets/embed.scss`
- [X] T046 [US2] Write `spec/integration/embed_reader_token_logging_spec.rb`, proving that the `Discourse-Embed-Reader-Token` and `Discourse-Embed-Session` header values are absent from Rails and Logster output, including when a request raises an error. Filter them if they are present (FR-007, R2)

**Checkpoint**: Private reading works and is safe with the shared cache. Do not enable it on a site before User Story 1 is ready

---

## Phase 4: User Story 1 - Comment under the article (Priority: P1) 🎯 MVP

**Goal**: A reader signed in on the host site comments under the article as a new or confirmed existing account. Admins set the host up on a first version of the host page.

**Independent Test**: Give a host a key and turn commenting on. Post as a new reader, then as an existing member before and after confirming the link (quickstart.md, scenarios 1–3).

### Tests for User Story 1

- [X] T047 [P] [US1] Extend `spec/services/embed_reader/sign_in_spec.rb`: new inactive account and link, username never taken from the email, no domain group or auto-approval, staged, inactive and secondary-email matches, staff and `developer_emails`, every refusal in R7, the account limit, and two simultaneous first visits
- [X] T048 [P] [US1] Write `spec/services/embed_reader/create_comment_spec.rb`, `spec/services/embed_reader/update_comment_spec.rb` and `spec/services/embed_reader/destroy_comment_spec.rb`: another host's topic, unreadable topic, closed, archived, slow mode, silenced, watched words, approval queue, trust level, other people's comments, and wider forum rights not applied
- [X] T049 [P] [US1] Write `spec/lib/embed_conversations/comment_guardian_spec.rb` and add examples to `spec/lib/new_post_manager_spec.rb`: only the category reply permission is waived, and only for the named article
- [X] T050 [P] [US1] Write `spec/services/embed_reader/request_link_confirmation_spec.rb`, `spec/services/embed_reader/confirm_link_spec.rb` and `spec/services/embed_reader/disconnect_link_spec.rb`: every transition in the States table of data-model.md that they cause, email limits, second-factor accounts, and reused or expired tokens
- [X] T051 [P] [US1] Write `spec/requests/embed_links_controller_spec.rb` with one example per row and endpoint in contracts/forum-pages.md, "Confirm a link" and "Linked sites in preferences"
- [X] T052 [P] [US1] Add comment, link request and sign-in outcome examples to `spec/requests/embed_reader_controller_spec.rb`, covering each status code in contracts/embed-http.md
- [X] T053 [P] [US1] Add link examples to `spec/models/user_spec.rb`, `spec/services/user_merger_spec.rb`, `spec/services/user_anonymizer_spec.rb`, `spec/services/user_destroyer_spec.rb` and `spec/jobs/activation_reminder_emails_spec.rb`: activation by another route, purge, reminder, merge, anonymize and delete (R7)
- [X] T054 [P] [US1] Write `spec/jobs/download_embed_reader_avatar_spec.rb`: member's own choice kept, existing accounts untouched, internal addresses refused, failure ignored
- [X] T055 [P] [US1] Write `spec/services/embeddable_host/generate_key_spec.rb`, `spec/services/embeddable_host/revoke_access_spec.rb`, `spec/services/embeddable_host/update_settings_spec.rb` and `spec/requests/embedding_hosts_controller_spec.rb` for admin access: key returned once, normal rotation, rotate and revoke, ignored fields, and 404 for everyone else
- [X] T056 [US1] Write `spec/system/embedded_conversations_spec.rb` with a host page on another origin: comment, edit, delete, held comment, expired token with text kept, sign-in handler and address, and account confirmation

### Sign-in and accounts

- [X] T057 [US1] Add routes for comments, link requests, link pages, linked sites and `/embedding` to `config/routes.rb`, and the strings for this story to `config/locales/server.en.yml` and `config/locales/client.en.yml`
- [X] T058 [US1] Extend `app/services/embed_reader/sign_in.rb` to create inactive accounts with `provisional` links and to return `confirmation_required`, `staff_account` and `unavailable`. Use the sign-up rules, email mutex and injected account limiter in R7 and R8 (depends on T039)
- [X] T059 [P] [US1] Add reader links to `app/models/user.rb`: association, hook moving `provisional` links to `pending` on activation, and `purge_unactivated` skipping linked accounts (R7)
- [X] T060 [P] [US1] Handle links when merging in `app/services/user_merger.rb`, when anonymizing in `app/services/user_anonymizer.rb`, and when deleting in `app/services/user_destroyer.rb`. Skip accounts created by a link in `app/jobs/scheduled/activation_reminder_emails.rb`
- [X] T061 [P] [US1] Create `app/jobs/regular/download_embed_reader_avatar.rb` using the strict fetch policy, following data-model.md `embeddable_host_reader_links.avatar_url` and `embeddable_host_reader_links.avatar_upload_id` (FR-015)
- [X] T062 [US1] Enqueue the avatar job from `app/services/embed_reader/sign_in.rb` when a created account's token has a new avatar address (depends on T058, T061)

### Link confirmation

- [X] T063 [US1] Create `app/services/embed_reader/request_link_confirmation.rb`, which creates or refreshes the `pending` link, sends the email and enforces the limit per address (R8, R12)
- [X] T064 [P] [US1] Create `app/services/embed_reader/confirm_link.rb`, which repeats all checks in contracts/forum-pages.md and consumes the token
- [X] T065 [P] [US1] Create `app/services/embed_reader/disconnect_link.rb`, limited to the member's own links
- [X] T066 [US1] Add the `embed_link_confirmation` email to `app/mailers/user_notifications.rb`, with its text in `config/locales/server.en.yml`, naming the host and the three consequences in contracts/forum-pages.md
- [X] T067 [US1] Create `app/controllers/embed_links_controller.rb` and `app/views/embed_links/show.html.erb` in the `no_ember` layout, refusing to be framed and never changing anything on GET (depends on T063, T064, T065, T066)
- [X] T068 [US1] List and disconnect linked sites in `frontend/discourse/app/templates/preferences/apps.gjs`, with a component in `frontend/discourse/app/components/embedding/linked-sites.gjs` and a test in `frontend/discourse/tests/integration/components/embedding/linked-sites-test.gjs`. Make the page reachable for members who have linked sites but no apps (depends on T067)

### Commenting

- [X] T069 [P] [US1] Create `lib/embed_conversations/comment_guardian.rb`, which waives only the category reply permission for one article (R9)
- [X] T070 [US1] Make `lib/new_post_manager.rb` use `args[:guardian] || user.guardian` in its checks, without storing the guardian in a queued payload (R9)
- [X] T071 [US1] Create `app/services/embed_reader/create_comment.rb`, with checks in the order given in contracts/embed-http.md, passing `first_post_checks` and typing times (depends on T069, T070)
- [X] T072 [P] [US1] Create `app/services/embed_reader/update_comment.rb` and `app/services/embed_reader/destroy_comment.rb` for the reader's own comments, never the article's first post
- [X] T073 [US1] Add `comment_box`, `own_comments` and a reader's own new comment beyond `embed_post_limit` to `lib/embed_conversations/thread.rb`, all outside the shared fragment (R4, R19)
- [X] T074 [US1] Add comment, raw text, edit, delete and link request actions to `app/controllers/embed_reader_controller.rb`, with rate limits and the account limiter passed to the sign-in service (depends on T058, T063, T071, T072, T073)
- [X] T075 [US1] Create `app/views/embed/_comment_box.html.erb` with a labelled text area, real buttons and a live region. Add **Sign in to comment** to `app/views/embed/comments.html.erb`, shown only when the feature and the host's commenting are on
- [X] T076 [US1] Add the comment box, edit, delete, account confirmation, token renewal, retry on `visibilitychange` and focus handling to `frontend/discourse/scripts/js/embed-reader.js`, keeping the text after any failure (depends on T074, T075)
- [X] T077 [US1] Handle **Sign in to comment** in `frontend/discourse/scripts/js/embed-application.js` and `frontend/discourse/scripts/js/embed-reader.js`, and `onSignIn` in `public/javascripts/embed.js`. Hide the button when there is neither an address nor a handler (depends on T076)
- [X] T078 [P] [US1] Style the comment box, status messages and confirmation prompt in `app/assets/stylesheets/embed.scss`

### First version of the host page (admins only)

- [X] T079 [P] [US1] Add the key generation, rotation and revocation actions to `app/models/user_history.rb` and `app/services/staff_action_logger.rb`, and remove user info and query values from logged addresses (R20)
- [X] T080 [US1] Create `app/services/embeddable_host/revoke_access.rb`, which deletes all keys and raises data-model.md `embeddable_hosts.access_epoch` (depends on T079)
- [X] T081 [US1] Create `app/services/embeddable_host/generate_key.rb` with normal rotation and rotate-and-revoke, following data-model.md `embeddable_host_keys.expires_at` and clearing data-model.md `embeddable_hosts.key_rotation_advised_at` (depends on T080)
- [X] T082 [US1] Create `app/services/embeddable_host/update_settings.rb` for data-model.md `embeddable_hosts.commenting_enabled` and `embeddable_hosts.sign_in_url`, logging the changed fields (depends on T079)
- [X] T083 [US1] Create `app/controllers/embedding_hosts_controller.rb` with index, show, update and key actions for admins, building responses from allowlisted fields as in contracts/host-management.md (depends on T081, T082)
- [X] T084 [US1] Add the `/embedding` and `/embedding/:id` pages in `frontend/discourse/app/routes/app-route-map.js`, `frontend/discourse/app/routes/embedding/`, `frontend/discourse/app/templates/embedding/` and `frontend/discourse/app/components/embedding/`, using FormKit for settings and a dialog that shows the key once with a copy button. Style them in `app/assets/stylesheets/common/base/embedding.scss`, imported in `app/assets/stylesheets/common/base/_index.scss` (depends on T083)
- [X] T085 [P] [US1] Write component tests for the settings form and key dialog in `frontend/discourse/tests/integration/components/embedding/host-settings-test.gjs` and `frontend/discourse/tests/integration/components/embedding/key-dialog-test.gjs`

**Checkpoint**: Quickstart scenarios 1–4 pass. Together with User Story 2, this is the MVP

---

## Phase 5: User Story 3 - A host team sets up its own host (Priority: P2)

**Goal**: An admin names a group as a host's team, and its members run that host, and only that host, without an admin.

**Independent Test**: Make a non-staff group the team of one of two hosts. As a member, complete every setting on that host and confirm that the other is unreachable (quickstart.md, scenario 5).

### Tests for User Story 3

- [X] T086 [P] [US3] Write `spec/services/embeddable_host/save_spec.rb` and add examples to `spec/requests/admin/embeddable_hosts_controller_spec.rb`: automatic and freely joinable groups refused, first team revokes nothing, changing or removing a team revokes keys and sessions, and changes are logged
- [X] T087 [P] [US3] Add examples to `spec/models/group_spec.rb`, `spec/models/group_user_spec.rb` and `spec/lib/group_manager_spec.rb`: free joining refused for a team, group deletion releases hosts, and both removal paths set the rotation reminder
- [X] T088 [P] [US3] Add `topic_create_allowed_for_group` examples to `spec/models/category_spec.rb`, and a check on saving to `spec/services/embeddable_host/update_settings_spec.rb`: a member's personal rights do not widen the choice
- [X] T089 [P] [US3] Add team access examples to `spec/requests/embedding_hosts_controller_spec.rb` for team, other team, former member, moderator, admin and anonymous, and add `embedding_hosts` examples to `spec/serializers/current_user_serializer_spec.rb`
- [X] T090 [P] [US3] Write `spec/system/embedding_host_page_spec.rb` with a page object in `spec/system/page_objects/pages/embedding_host.rb`: user menu, key, commenting, category, and a 404 for the other host

### Implementation for User Story 3

- [X] T091 [US3] Add team, category, rotation reminder and user menu strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [X] T092 [P] [US3] Add `topic_create_allowed_for_group(group)` to `app/models/category.rb` (R15)
- [X] T093 [P] [US3] Refuse `public_admission` for host teams and release hosts through the revocation service before deletion, in `app/models/group.rb`
- [X] T094 [P] [US3] Set data-model.md `embeddable_hosts.key_rotation_advised_at` when someone leaves the team, from a commit hook in `app/models/group_user.rb` and from the bulk removal in `lib/group_manager.rb` (R15)
- [X] T095 [US3] Create `app/services/embeddable_host/save.rb` for admin changes, enforcing data-model.md `embeddable_hosts.team_group_id` and revoking access in the same transaction when the team changes (depends on T080)
- [X] T096 [US3] Use the save service in `app/controllers/admin/embeddable_hosts_controller.rb` and add `team_group_id` to `app/serializers/embeddable_host_serializer.rb` (depends on T095)
- [X] T097 [US3] Add the team field, with a warning before saving that keys and sign-ins will be revoked, to `frontend/discourse/admin/components/admin-embedding-host-form.gjs`. Update `frontend/discourse/admin/models/embedding.ts` and `frontend/discourse/type-tests/models/admin-content-test.ts` (depends on T096)
- [X] T098 [US3] Accept `category_id` in `app/services/embeddable_host/update_settings.rb`, checked against the team's group on saving. Admins may choose any category (FR-040; depends on T092)
- [X] T099 [US3] Give current team members access to their own hosts in `app/controllers/embedding_hosts_controller.rb`, checked on every request, and add `categories` and `category_status` (depends on T098)
- [X] T100 [US3] Add `embedding_hosts` to `app/serializers/current_user_serializer.rb` for team members only, and update `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts` (R16)
- [X] T101 [US3] Add the **Embedding** entry to `frontend/discourse/app/components/user-menu/profile-tab-content.gjs` and extend `frontend/discourse/tests/acceptance/user-menu-test.js` (depends on T100)
- [X] T102 [US3] Add the category chooser, category warnings, rotate-and-revoke and rotation notice to `frontend/discourse/app/components/embedding/`, and extend `frontend/discourse/tests/integration/components/embedding/host-settings-test.gjs` (depends on T099)

**Checkpoint**: Quickstart scenario 5 passes

---

## Phase 6: User Story 4 - A host team moderates its own comments (Priority: P2)

**Goal**: The team handles flags, held comments and topic state on its own articles and nowhere else.

**Independent Test**: Put a host's article and an unrelated topic in one category. Flag a post in each and check that the team can see and handle only the first (quickstart.md, scenario 6).

### Tests for User Story 4

- [X] T103 [P] [US4] Write `spec/lib/guardian/embed_host_guardian_spec.rb` with every row of the permissions table for each topic under "Required tests" in contracts/moderation-permissions.md. Repeat after leaving the group and with the feature off, where no queries may be added
- [X] T104 [P] [US4] Add host team examples to `spec/models/reviewable_spec.rb`, `spec/models/reviewable_flagged_post_spec.rb`, `spec/models/reviewable_queued_post_spec.rb`, `spec/models/reviewable_post_spec.rb`, `spec/models/reviewable_claimed_topic_spec.rb` and `spec/jobs/notify_reviewable_spec.rb`
- [X] T105 [P] [US4] Add host team examples to `spec/lib/post_destroyer_spec.rb`, `spec/lib/post_action_creator_spec.rb` and `spec/lib/topic_view_spec.rb`: delete, restore, hide only, and hidden and deleted comments visible on own articles only
- [X] T106 [P] [US4] Write `spec/requests/embed_host_team_data_exposure_spec.rb`, searching every review queue, topic and host page response for the email and IP addresses of all test accounts (FR-043)
- [X] T107 [P] [US4] Write `spec/system/embed_host_moderation_spec.rb`: handle a flag, hide a comment and close the topic as a team member

### Implementation for User Story 4

- [X] T108 [US4] Create `lib/guardian/embed_host_guardian.rb` with `is_embed_host_moderator?(topic)` and a scope for owned articles, include it in `lib/guardian.rb`, and keep results for the length of the request (R10)
- [X] T109 [P] [US4] Add the rule to the listed checks in `lib/guardian/post_guardian.rb` (depends on T108)
- [X] T110 [P] [US4] Add the rule to `can_review_topic?`, close, open, pin in category and visibility checks in `lib/guardian/topic_guardian.rb`. Do not extend `can_perform_action_available_to_group_moderators?`, which is aliased to other actions (depends on T108)
- [X] T111 [P] [US4] Add the rule to `can_see_review_queue?` and `reviewable_post_scope` in `lib/guardian/user_guardian.rb` (depends on T108)
- [X] T112 [P] [US4] Show deleted comments to the host team through `unfiltered_posts` in `lib/topic_view.rb` (depends on T108)
- [X] T113 [US4] Allow the host team to delete and restore comments in `lib/post_destroyer.rb` (depends on T109)
- [X] T114 [US4] Accept `take_action` from the host team for hiding only in `lib/post_action_creator.rb`, and offer that option in `frontend/discourse/app/components/modal/flag.gjs`. Send the permission in `app/serializers/post_serializer.rb` and update `frontend/discourse/app/models/post.ts` and `frontend/discourse/type-tests/models/post-test.ts` (depends on T109)
- [X] T115 [US4] Extend `viewable_by`, its early return for people who are neither staff nor category moderators, and `notify_users` in `app/models/reviewable.rb`, limited to the three types in contracts/moderation-permissions.md (depends on T108)
- [X] T116 [US4] Withhold "agree and edit" in `app/models/reviewable_flagged_post.rb` and raw editing in `app/models/reviewable_queued_post.rb` from people present only as a host team, and check the actions in `app/models/reviewable_post.rb` (depends on T115)
- [X] T117 [P] [US4] Include the team's group for its own items only in `app/jobs/regular/notify_reviewable.rb` and `app/models/reviewable_claimed_topic.rb` (depends on T115)
- [X] T118 [US4] Log approval and rejection of held comments by host teams in `app/models/reviewable_queued_post.rb` and `app/services/staff_action_logger.rb` (FR-053; depends on T116)
- [X] T119 [US4] Review `app/serializers/reviewable_serializer.rb` and the serializers for the three review types, and withhold non-public account data from host teams (FR-043; depends on T115)
- [X] T120 [US4] Check that the review link, review queue and topic menu in `frontend/discourse/app/` follow the server's permission fields for people who are not staff, and correct any that check only for staff or category moderators (depends on T114, T115)

**Checkpoint**: Quickstart scenario 6 passes

---

## Phase 7: User Story 5 - Continue on the forum (Priority: P2)

**Goal**: **Open full discussion** opens the topic in a new tab, signed in as the same account.

**Independent Test**: In a browser that blocks third-party cookies, follow the button as a confirmed, an unconfirmed and a suspended reader (quickstart.md, scenario 7).

### Tests for User Story 5

- [X] T121 [P] [US5] Write `spec/lib/embed_conversations/hand_off_spec.rb` and `spec/services/embed_reader/issue_hand_off_spec.rb`: single use, 60-second life, revoked host, disconnected link, and destination fixed to the article
- [X] T122 [P] [US5] Write `spec/requests/embed_continue_controller_spec.rb` with one example per row of the `POST /embed/continue` table in contracts/forum-pages.md, plus a wrong or missing `Origin`
- [X] T123 [P] [US5] Add provisional account examples to `spec/requests/embed_links_controller_spec.rb`: confirming by email from this path signs in, while confirming from the embed prompt does not
- [X] T124 [US5] Add **Open full discussion** scenarios to `spec/system/embedded_conversations_spec.rb`, including a browser signed in as another account

### Implementation for User Story 5

- [X] T125 [US5] Add the `/embed/reader/hand-off` and `/embed/continue` routes to `config/routes.rb` and the strings for this story to `config/locales/server.en.yml`
- [X] T126 [US5] Extract the suspension, approval and IP checks from `app/controllers/session_controller.rb` into `app/controllers/concerns/login_checks.rb` without changing behavior; `spec/requests/session_controller_spec.rb` must pass unedited
- [X] T127 [P] [US5] Create `lib/embed_conversations/hand_off.rb`, following the hand-off code record in data-model.md (Redis records) and read with `GETDEL`
- [X] T128 [US5] Create `app/services/embed_reader/issue_hand_off.rb` and its action in `app/controllers/embed_reader_controller.rb` (depends on T127)
- [X] T129 [US5] Create `app/controllers/embed_continue_controller.rb` and `app/views/embed_continue/show.html.erb` in the `no_ember` layout, with the `Origin` check, account switching, `LoginSecondFactor` and data-model.md `embeddable_host_reader_links.last_continued_at` (R11; depends on T126, T127)
- [X] T130 [US5] Offer the confirmation email to accounts created from the embed, and let its link confirm, sign in and open the topic, in `app/controllers/embed_links_controller.rb` and `app/services/embed_reader/confirm_link.rb` (depends on T129)
- [X] T131 [US5] Add **Open full discussion** to `app/views/embed/_thread.html.erb` and `frontend/discourse/scripts/js/embed-reader.js`: open the tab during the click, submit the code to it, and fall back to the topic address. Visitors get a normal link, and embeds with the feature off keep today's text (depends on T128, T129)

**Checkpoint**: Quickstart scenario 7 passes in Chrome, Safari and Firefox

---

## Phase 8: User Story 6 - New articles are open for comments when published (Priority: P3)

**Goal**: The host's feed creates and updates topics, and the host page shows the result of the last check.

**Independent Test**: Point a host at a test feed. Add an entry, change it, add another host's entry, then break the feed (quickstart.md, scenario 8).

### Tests for User Story 6

- [X] T132 [P] [US6] Write `spec/lib/embed_conversations/feed_parser_spec.rb` with fixtures in `spec/fixtures/feed/`: RSS 2.0, Atom 1.0, sitemap, DOCTYPE refused, malformed and empty documents
- [X] T133 [P] [US6] Write `spec/jobs/poll_embed_feeds_spec.rb` and `spec/jobs/poll_embed_feed_spec.rb`: interval, one host's failure not delaying another, 5 MB limit, 100 new entries with the rest taken next time, each outcome, and no excerpt or status when blocked
- [X] T134 [P] [US6] Write `spec/jobs/import_embed_feed_entry_spec.rb`: create, update without a second topic, another host's address, final address outside the host, deleted topic not recreated, author tag ignored, scripts removed, and retry limit
- [X] T135 [P] [US6] Add examples to `spec/jobs/pull_hotlinked_images_spec.rb` and `spec/lib/hotlinked_media_downloader_spec.rb`: approved internal images fetched for the first post and refused in comments
- [X] T136 [P] [US6] Add feed and intranet examples to `spec/requests/embedding_hosts_controller_spec.rb`, `spec/requests/admin/embeddable_hosts_controller_spec.rb` and `spec/services/embeddable_host/update_settings_spec.rb`, including approvals disabled by the operator

### Implementation for User Story 6

- [X] T137 [US6] Add feed outcome, intranet and error strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [X] T138 [P] [US6] Create `lib/embed_conversations/feed_parser.rb`, using `FeedItemAccessor` and `rss` for RSS and Atom and Nokogiri for sitemaps (R13)
- [X] T139 [US6] Add `sanitize:`, owning host and fetch policy options to `import`, `import_remote` and `find_remote` in `app/models/topic_embed.rb`. Feed imports ignore the author named in the page (FR-048, R13)
- [X] T140 [US6] Sanitize visit-triggered imports and use the additive fetch policy while the feature is on, in `app/jobs/regular/retrieve_topic.rb` and `lib/topic_retriever.rb` (depends on T139)
- [X] T141 [US6] Create `app/jobs/regular/import_embed_feed_entry.rb` as a low-priority job that checks the entry's address and its final address against the same host, following data-model.md `embeddable_host_feed_entries.outcome` and `embeddable_host_feed_entries.attempts` (depends on T139)
- [X] T142 [US6] Create `app/jobs/regular/poll_embed_feed.rb` with a mutex per host and the strict policy, following data-model.md `embeddable_host_feed_checks.outcome`, `embeddable_host_feed_checks.response_status`, `embeddable_host_feed_checks.response_excerpt`, `embeddable_host_feed_entries.fingerprint` and `embeddable_host_feed_entries.last_seen_at` (depends on T138, T141)
- [X] T143 [US6] Create `app/jobs/scheduled/poll_embed_feeds.rb`, which runs each minute and enqueues hosts that are due (depends on T142)
- [X] T144 [US6] Pass the additive policy for an article's first post only, in `app/jobs/regular/pull_hotlinked_images.rb` and `lib/hotlinked_media_downloader.rb` (R14)
- [X] T145 [US6] Accept data-model.md `embeddable_hosts.intranet_host_names` in `app/services/embeddable_host/save.rb`, `app/controllers/admin/embeddable_hosts_controller.rb` and, for admins only, `app/serializers/embeddable_host_serializer.rb` (depends on T095)
- [X] T146 [US6] Add the approved internal names field to `frontend/discourse/admin/components/admin-embedding-host-form.gjs`, hidden when the operator disallows it, and update `frontend/discourse/admin/models/embedding.ts` and `frontend/discourse/type-tests/models/admin-content-test.ts` (depends on T145)
- [X] T147 [US6] Accept data-model.md `embeddable_hosts.feed_url` and `embeddable_hosts.intranet_enabled` in `app/services/embeddable_host/update_settings.rb`, clearing feed records when the address changes
- [X] T148 [US6] Return `intranet` and `feed_check` as in contracts/host-management.md from `app/controllers/embedding_hosts_controller.rb`, showing approved names to admins only (depends on T147)
- [X] T149 [US6] Add the feed address, **Intranet host** and feed status to the host page in `frontend/discourse/app/components/embedding/`, showing the response only as text, with a test in `frontend/discourse/tests/integration/components/embedding/feed-status-test.gjs` (depends on T148)

**Checkpoint**: Quickstart scenario 8 passes

---

## Phase 9: User Story 7 - Host reporting (Priority: P3)

**Goal**: The team sees 30-day numbers and downloads a commenter list without contact details.

**Independent Test**: With commenters linked through two hosts and one not linked, download one host's list and check its rows and columns (quickstart.md, scenario 9).

### Tests for User Story 7

- [X] T150 [P] [US7] Write `spec/lib/embed_conversations/report_spec.rb` and `spec/lib/embed_conversations/commenter_list_spec.rb`: totals, unreadable articles counted but not listed, exact columns, another host's reader id absent, visible comments only, inclusive UTC dates and formula prefixes
- [X] T151 [P] [US7] Add report and download examples to `spec/requests/embedding_hosts_controller_spec.rb`: access, 366-day limit, and the log entry written before the file is sent

### Implementation for User Story 7

- [X] T152 [US7] Add the report and `commenters.csv` routes to `config/routes.rb`, and strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [X] T153 [P] [US7] Create `lib/embed_conversations/report.rb`, with 50 articles per page (R17)
- [X] T154 [P] [US7] Create `lib/embed_conversations/commenter_list.rb` with the columns and rules in contracts/host-management.md
- [X] T155 [P] [US7] Add the `embeddable_host_commenters_export` action to `app/models/user_history.rb` and `app/services/staff_action_logger.rb`
- [X] T156 [US7] Add the report and download actions to `app/controllers/embedding_hosts_controller.rb`, returning the CSV directly rather than through the export job (depends on T152, T153, T154, T155)
- [X] T157 [US7] Add reports and the period download to the host page in `frontend/discourse/app/components/embedding/host-report.gjs`, with a test in `frontend/discourse/tests/integration/components/embedding/host-report-test.gjs` (depends on T156)

**Checkpoint**: Quickstart scenario 9 passes. All stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks across all stories, and general availability

- [X] T158 [P] Write `spec/requests/embedded_conversations_disabled_spec.rb`: every new route returns 404 with the setting off, jobs do nothing, host team rights stop, and configuration returns when it is turned on again (FR-001)
- [X] T159 [P] Write `docs/developer-guides/docs/06-general-guides/06-embedded-conversations.md` with Node, PHP and Python signing examples, rotation, clock differences and caching advice (contracts/reader-token.md)
- [X] T160 [P] Point admins to the new options and the guide beside the embed code in `frontend/discourse/admin/templates/admin-embedding/index.gjs`
- [X] T161 Add a low-priority problem check for sites that have a host and no team in `app/services/problem_check/embed_host_without_team.rb`, with strings in `config/locales/server.en.yml` and a spec in `spec/services/problem_check/embed_host_without_team_spec.rb`. Merge it in the general availability release, not before (R18)
- [X] T162 Run the performance check in quickstart.md against SC-003 and SC-004, and fix slow queries in `lib/embed_conversations/thread.rb` and `app/controllers/embed_reader_controller.rb`
- [ ] T163 Run the accessibility check in quickstart.md and fix problems in `app/views/embed/`, `app/views/embed_links/`, `app/views/embed_continue/` and `frontend/discourse/app/components/embedding/`. *Done: keyboard-only run (`spec/system/embedded_conversations_spec.rb`), automated scan, and fixes. Remaining: a run with a real screen reader*
- [X] T164 Run every suite in `specs/001-embedded-conversations/quickstart.md`, and confirm that the existing suites it lists pass with their original examples unedited
- [ ] T165 Work through scenarios 1–10 in `specs/001-embedded-conversations/quickstart.md`, using two real HTTPS domains with Safari and Firefox at default privacy settings. *Done: scenarios 1–3 and 7 over HTTPS in Firefox, WebKit and Chromium on Linux with two test domains; the others through automated specs. Remaining: a run in Safari itself, on real domains*
- [X] T166 Run `bin/lint --fix` on all changed files and `pnpm lint:types` from the repository root

---

## Dependencies & Execution Order

### Story completion order

```text
Setup → Foundational → US2 → US1 ─┬→ US3 ─┬→ US4
                                  │       ├→ US6
                                  │       └→ US7
                                  └→ US5
                       (all chosen stories) → Polish
```

| Story | Requires | Why |
|---|---|---|
| US2 | Foundational | Tested with fabricated links and keys |
| US1 | US2 | Adds to its controller, thread, sign-in service and script |
| US3 | US1 | Extends the host page, settings service and revocation service |
| US5 | US1 | Needs accounts, links and the confirmation page |
| US4 | US3 | The Guardian work needs only Foundational and can start early with a fabricated team. The story needs team assignment to be usable |
| US6 | US3 | Extends the save service, admin form and host page |
| US7 | US3 | Extends the host page and its access rules. `Report` and `CommenterList` need only Foundational |

### Within each story

- Write the tests first and see them fail
- Then routes and strings, models, services, controllers and interface
- Tasks without [P] run in the order listed. "Depends on" names the dependencies that matter most

### Shared files

These files are changed by several stories, so agree on the order when stories run side by side: `config/routes.rb`, the `en` locale files, `app/controllers/embedding_hosts_controller.rb`, `app/controllers/embed_reader_controller.rb`, `app/services/staff_action_logger.rb`, `app/models/user_history.rb`, `frontend/discourse/scripts/js/embed-reader.js` and `frontend/discourse/app/components/embedding/`.

---

## Parallel Examples

Each line is a set that can run at the same time once its dependencies are done.

```text
Foundational  tests:   T010 T011 T012 T013 T014 T015 T016
              models:  T017 T018 T019 T020
US2           tests:   T030 T031 T032 T033 T034
              code:    T042 T045, beside T036
US1           tests:   T047 T048 T049 T050 T051 T052 T053 T054 T055
              code:    T059 T060 T061 T069 T079
US3           tests:   T086 T087 T088 T089 T090
              code:    T092 T093 T094
US4           tests:   T103 T104 T105 T106 T107
              code:    T109 T110 T111 T112, after T108
US5           tests:   T121 T122 T123
              code:    T127, beside T126
US6           tests:   T132 T133 T134 T135 T136
              code:    T138, beside T139
US7           tests:   T150 T151
              code:    T153 T154 T155
```

With several developers, US5 can run beside US3 after US1. After US3, US4, US6 and US7 can run side by side.

---

## Implementation Strategy

### MVP: User Stories 2 and 1

1. Complete Setup and Foundational
2. Complete US2, then US1. US1 alone is not a safe release, because it shows signed-in readers different content
3. **Stop and validate** with quickstart scenarios 1–4 and 10
4. Enable on a test site. Admins set up hosts at this stage

### Incremental delivery

Each story can be merged while `embedded_conversations_enabled` is off. After the MVP, US3 and US4 move the work to host teams, US5 brings readers to the forum, and US6 and US7 complete the feature. T161 waits for general availability.

### Approvals needed outside these tasks

These do not block implementation, but they do block the beta: sign-off of deviations D1–D10 in spec.md, and the items under "Decisions to review" in plan.md.

---

## Notes

Choices made while generating this list, because nobody was available to ask:

- **Tests are included**, for the reason given at the top.
- **US2 precedes US1**, following the plan's delivery order.
- **`embed-reader.js` is its own script tag.** The plan describes `embed-application.js` as its entrypoint, but `config/initializers/assets.rb` serves `frontend/discourse/scripts` as plain files that are not bundled. For the same reason, system specs cover it rather than QUnit.
- **Two additions to the plan's file list**: `lib/topic_retriever.rb`, which performs visit-triggered imports, and the early return in `Reviewable.viewable_by`, which would otherwise hide the queue from host teams.
