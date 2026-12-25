---

description: "Task list for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The specification sets test-based outcomes (SC-005, SC-006, SC-011, SC-012) and the plan requires specs for each behaviour.

**Organization**: Tasks are grouped by user story, in the specification's priority order.

> **Release gate**: User Stories 1, 2 and 3 can be merged separately with the setting off, but must be released together. No host may go live before all three are done.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no unfinished dependency)
- **[Story]**: The user story the task belongs to

## Conventions for every task

- Paths are relative to the repository root. `R1` to `R19` are sections of [research.md](./research.md).
- "Rules: data-model.md `table.column`" means that column's row in [data-model.md](./data-model.md) is the full definition. It is not repeated here.
- Load the matching repository skill first: migrations, services, site settings, RSpec, QUnit, TypeScript, frontend conventions, HTML/CSS, admin UI.
- Every entry point asks `EmbeddedConversations.enabled?`. With the setting off, behaviour must be exactly as today, and existing specs must pass without edits.
- Strings go in `config/locales/server.en.yml` or `config/locales/client.en.yml`. Each story has one strings task, to avoid conflicts between parallel tasks.
- Write each story's tests first and see them fail.

## Decisions made while writing these tasks

Nobody was available to confirm these.

| # | Decision | Reason |
|---|---|---|
| D1 | Phases follow the spec's story order, not the plan's delivery phases. New-account sign-in and commenting are in US1; linking existing accounts is in US2. | Each story can be tested alone. US1 is safe by itself, because it answers `connect_required` and never links an existing account. |
| D2 | The strict address policy applies to a host's fetches once it has a team, commenting on or a feed address. Other hosts keep today's policy. | FR-058 says existing hosts keep working. Some may rely on `allowed_internal_hosts`. This narrows R15, so confirm it with the plan's other open questions. |
| D3 | The access epoch is stored in Redis, with an in-process copy kept current by `DistributedCache`. | A restarted process has an empty `DistributedCache` and could otherwise serve a page cached under an older epoch. |
| D4 | The AI plugin's topic timer and slow mode tools stop relying on `can_moderate_topic?` alone. | They would otherwise give host teams two rights that [permissions.md](./contracts/permissions.md) withholds. The plan does not mention this. |
| D5 | Connections made before email confirmation (FR-010) are shown in a site-wide notice linking to **Preferences > Apps**, until acknowledged. | The contract has the acknowledge endpoint but does not say where the notice appears. |
| D6 | The general availability notice (FR-058) is an admin dashboard problem check, shown when the feature is on and a host has no team. | It uses an existing mechanism that clears itself. |

### Decisions made while implementing

Nobody was available to confirm these either.

| # | Decision | Reason |
|---|---|---|
| D7 | The access epoch is read from Redis on every embed page view, without the in-process copy that D3 describes. | One small read. No process can serve a page cached under an older epoch. |
| D8 | The reader endpoints were written once in their final form, so the US1 stopgaps in T041 and T069 never existed. | The stories are released together. |
| D9 | Failed tokens are limited to 30 per address, checked first, and 1,000 per host. The host's limit only affects failing tokens. | Somebody sending bad tokens must not lock out a host's real readers. |
| D10 | `PUT /embed-hosts/:id.json` refuses admin-only fields for admins too. The category is checked only when it changes. | One rule for the page. A team can still save when an admin chose a category that the team could not. |
| D11 | Removing a team skips the host's validations. | A group can always be deleted, even if an older host has settings that are no longer valid. |
| D12 | Admin requests that send `team_group_id` or `intranet` while the feature is off are accepted and those fields are ignored. | With the setting off, the endpoint must behave as it does today. |
| D13 | A feed check that stops at its time limit reports `more_pending`, as it does at 100 new entries. | The next check continues in both cases. |
| D14 | Feed checks do not re-create articles that staff deleted, keep the author of existing articles, and try a refused entry again after six hours. | A feed must not undo moderation, or repeat the same failing request every few minutes. |
| D15 | The report lists the 100 most discussed articles of the last 30 days. | It keeps the page small on large sites. |
| D16 | The page learns whether to prompt from `GET /embed-continue.json`, after an address ending in `?embed_continue=1`. The emailed login link carries `?topic_id=`. | Nothing about the reader appears in an address. |
| D17 | **Preferences > Apps** is linked in the preferences menu while the feature is on. | The page existed but nothing linked to it, so members could not find their connections. |
| D18 | A host's stored article addresses are lower case, so `allowed_paths` with upper-case letters do not match them. | Existing behaviour, left as it is. |
| D19 | In the continue spec, "another browser" is the same browser without its cookies. | Starting a second browser hung in the environment used. The existing `dismissing_new_spec.rb` hung there in the same way. |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency, switch and settings

- [X] T001 Add `jwt` as a direct dependency in `Gemfile`, keeping the version already locked, and update `Gemfile.lock`
- [X] T002 Add the five site settings with `area: "embedding"` to `config/site_settings.yml` and their descriptions to `config/locales/server.en.yml`. Defaults and limits: data-model.md `Settings.embedded_conversations_enabled`, data-model.md `Settings.embedded_conversations_max_token_lifetime_hours`, data-model.md `Settings.embedded_conversations_feed_interval_minutes`, data-model.md `Settings.embedded_conversations_min_trust_level`, data-model.md `Settings.embedded_conversations_max_new_accounts_per_host_per_hour`
- [X] T003 Create `lib/embedded_conversations.rb` with `EmbeddedConversations.enabled?` and single definitions of the provisional token claim names and warning codes from [embed-script.md](./contracts/embed-script.md), so a rename touches one file

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, keys, article ownership, cache safety and the address policy

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and models

- [X] T004 Generate a migration in `db/migrate/` creating the six new tables with the columns, defaults and indexes under "New tables" in data-model.md, including the partial unique index on current keys
- [X] T005 Generate a migration in `db/migrate/` adding the nine columns under "Changed tables" in data-model.md to `embeddable_hosts` and `topic_embeds`
- [X] T006 Generate a concurrent-index migration in `db/migrate/` for `embeddable_hosts (team_group_id)`, `topic_embeds (embeddable_host_id, topic_id)` and `topic_embeds (topic_id)`
- [X] T007 Run the migrations, then update `db/structure.sql` with `bin/rake db:dump_structure` and check it with `bin/rake db:check_structure_dump` (depends on T004–T006)
- [X] T008 [P] Create `lib/embedded_conversations/secret_box.rb`: AES-256-GCM encryption with a key derived from `secret_key_base`, reporting an unreadable value as such and not raising (R4). Spec in `spec/lib/embedded_conversations/secret_box_spec.rb`
- [X] T009 Create `app/models/embeddable_host_key.rb` with current and previous lookup, `rotate!` and `revoke_all!` as in "Sign-in key" under data-model.md State changes. Exclude the secret from `inspect` and serialization. Rules: data-model.md `embeddable_host_keys.embeddable_host_id`, data-model.md `embeddable_host_keys.encrypted_secret`, data-model.md `embeddable_host_keys.created_by_id`, data-model.md `embeddable_host_keys.expires_at`. Spec in `spec/models/embeddable_host_key_spec.rb` covering a second rotation within the hour (depends on T007, T008)
- [X] T010 [P] Create `app/models/embed_reader_link.rb` with an `active?` check that is false for staff, `Developer.configured_email?`, suspended, inactive and unapproved users. Rules: data-model.md `embed_reader_links.embeddable_host_id`, data-model.md `embed_reader_links.reader_id`, data-model.md `embed_reader_links.user_id`, data-model.md `embed_reader_links.origin`, data-model.md `embed_reader_links.approved_at`, data-model.md `embed_reader_links.acknowledged_at`, data-model.md `embed_reader_links.avatar_url`, data-model.md `embed_reader_links.avatar_upload_id`, data-model.md `embed_reader_links.last_seen_at`, data-model.md `embed_reader_links.last_continued_at`. Spec in `spec/models/embed_reader_link_spec.rb` (depends on T007)
- [X] T011 [P] Create `app/models/embed_comment.rb`. Rules: data-model.md `embed_comments.post_id`, data-model.md `embed_comments.embeddable_host_id` (depends on T007)
- [X] T012 [P] Create `app/models/embed_host_daily_stat.rb` with an atomic upsert that increments one day's total. Rules: data-model.md `embed_host_daily_stats.embeddable_host_id`, data-model.md `embed_host_daily_stats.date`, data-model.md `embed_host_daily_stats.started_count`. Spec in `spec/models/embed_host_daily_stat_spec.rb` (depends on T007)
- [X] T013 [P] Create `app/models/embed_connection_request.rb`. Rules: data-model.md `embed_connection_requests.embeddable_host_id`, data-model.md `embed_connection_requests.reader_id`, data-model.md `embed_connection_requests.user_id`, data-model.md `embed_connection_requests.token_hash`, data-model.md `embed_connection_requests.email_token_hash`, data-model.md `embed_connection_requests.expires_at`, data-model.md `embed_connection_requests.consumed_at` (depends on T007)
- [X] T014 [P] Create `app/models/embeddable_host_feed_check.rb` with the status list. Rules: data-model.md `embeddable_host_feed_checks.embeddable_host_id`, data-model.md `embeddable_host_feed_checks.next_check_at`, data-model.md `embeddable_host_feed_checks.checked_at`, data-model.md `embeddable_host_feed_checks.status`, data-model.md `embeddable_host_feed_checks.http_status`, data-model.md `embeddable_host_feed_checks.entry_count`, data-model.md `embeddable_host_feed_checks.created_count`, data-model.md `embeddable_host_feed_checks.updated_count`, data-model.md `embeddable_host_feed_checks.ignored_count`, data-model.md `embeddable_host_feed_checks.response_excerpt` (depends on T007)
- [X] T015 Extend `app/models/embeddable_host.rb`: associations, validations, `ORDER BY id` in `record_for_url`, and the clean-up in the "Host deleted" row under data-model.md State changes. Rules: data-model.md `embeddable_hosts.team_group_id`, data-model.md `embeddable_hosts.commenting_enabled`, data-model.md `embeddable_hosts.sign_in_url`, data-model.md `embeddable_hosts.feed_url`, data-model.md `embeddable_hosts.intranet`, data-model.md `embeddable_hosts.session_epoch`, data-model.md `embeddable_hosts.account_limit_reached_at`. Extend `spec/models/embeddable_host_spec.rb`, including deletion through its category (depends on T009–T014)
- [X] T016 [P] Add fabricators for the new models in `spec/fabricators/embedded_conversations_fabricator.rb`, and a helper that signs reader tokens in `spec/support/embedded_conversations_helper.rb` (depends on T009–T014)

### Article ownership

- [X] T017 Create `lib/embedded_conversations/article_host.rb` (R3): resolve a topic's host, fill a missing value on demand, and clear affected articles, all under a transaction-level advisory lock on the hostname. Null grants nothing. Rule: data-model.md `topic_embeds.embeddable_host_id`. Spec in `spec/lib/embedded_conversations/article_host_spec.rb` covering overlapping paths and a late writer (depends on T015)
- [X] T018 Create `app/jobs/regular/assign_embed_article_hosts.rb` to assign owners in batches. Enqueue it from host create, delete, hostname and path changes in `app/models/embeddable_host.rb`, and from the setting being turned on in `config/initializers/014-track-setting-changes.rb`. Spec in `spec/jobs/assign_embed_article_hosts_spec.rb` (depends on T017)
- [X] T019 Set the owner when an article is created, in `app/models/topic_embed.rb`, and add a case to `spec/models/topic_embed_spec.rb` (depends on T017)

### Shared cache and outbound addresses

- [X] T020 Create `lib/embedded_conversations/access_epoch.rb` (R8, D3) and add it to the `/embed/` part of the key in `lib/middleware/anonymous_cache.rb`. Extend `spec/lib/middleware/anonymous_cache_spec.rb`, including a process that starts with an empty local copy
- [X] T021 Raise the epoch on every event listed in R8, from `app/models/category.rb`, `app/models/topic.rb`, `app/models/embeddable_host.rb` and `config/initializers/014-track-setting-changes.rb`. Spec in `spec/lib/embedded_conversations/access_epoch_spec.rb` (depends on T015, T020)
- [X] T022 Add `FinalDestination.with_address_policy` in `lib/final_destination.rb`, read by `validate_uri_format` there and by `lookup_and_filter_ips` in `lib/final_destination/ssrf_detector.rb`. Behaviour outside the block must not change
- [X] T023 Create `lib/embedded_conversations/address_policy.rb` with the strict policy from R15 and the rule in D2 for which hosts it covers. Leave out the intranet exception, which US8 adds. Spec in `spec/lib/embedded_conversations/address_policy_spec.rb` covering redirects, DNS change between checks, IPv6, IPv4-mapped IPv6, the forum's hostname, `allowed_internal_hosts` and metadata addresses (depends on T022)

**Checkpoint**: Foundation ready. Until US4, hosts and keys are configured from the console.

---

## Phase 3: User Story 1 - Comment under the article (Priority: P1) 🎯 MVP

**Goal**: A reader signed in on the host site comments in the embed without signing up again.

**Independent Test**: With one host that has a key and commenting on, open an article with a valid token for a new reader, post a comment, and see it in the embed and on the topic.

### Tests for User Story 1

- [X] T024 [P] [US1] Spec for token checks in `spec/lib/embedded_conversations/reader_token_spec.rb`: every rule and warning code in [embed-script.md](./contracts/embed-script.md), including `none`, another host's key and the previous key before and after its hour
- [X] T025 [P] [US1] Spec for the session value in `spec/lib/embedded_conversations/session_spec.rb`: wrong token, wrong host, old epoch, expiry, tampering
- [X] T026 [P] [US1] Spec for sign-in in `spec/services/embedded_conversations/reader/sign_in_spec.rb`: new account, simultaneous first uses, registration rules (R9), unconfirmed email, no email-domain groups, secondary and normalised email matches, staff and developer emails, account limit, and an existing account left untouched and unnamed
- [X] T027 [P] [US1] Service specs in `spec/services/embedded_conversations/comment/create_spec.rb`, `update_spec.rb` and `destroy_spec.rb` in the same directory: only the category reply rule is waived, held comments, closed and archived topics, silenced users, minimum trust level, edit conflicts, and posts not made through this host's embed
- [X] T028 [P] [US1] Request spec in `spec/requests/embed_readers_controller_spec.rb` for [reader-api.md](./contracts/reader-api.md): statuses, identical 404 bodies, `no-store`, `Origin`, ignored forum cookies, ignored parameters, rate limits, and no token in the log
- [X] T029 [P] [US1] Extend `spec/requests/embed_controller_spec.rb`: with commenting on, the shared page is the anonymous view even with a forum cookie; with it off, output is unchanged
- [X] T030 [P] [US1] System spec in `spec/system/embedded_conversations/comment_spec.rb` with a cross-origin host page: comment, edit, delete, sign in without a page load, expired token keeping the draft, `onSignIn`, and keyboard-only use

### Implementation for User Story 1

- [X] T031 [US1] Add the comment box, sign-in, state, error and warning strings to `config/locales/server.en.yml`
- [X] T032 [P] [US1] Create `lib/embedded_conversations/reader_token.rb`: HS256 only, 4 KB limit, all rules in the token contract, returning a warning code on refusal
- [X] T033 [P] [US1] Create `lib/embedded_conversations/session.rb` (R5)
- [X] T034 [P] [US1] Create `lib/embedded_conversations/comment_list.rb` (R7): anonymous permission check first, then HTML cached per topic and locale behind a lock, serving the previous copy while one process renders, with replacement after a comment. Spec in `spec/lib/embedded_conversations/comment_list_spec.rb` counting renders
- [X] T035 [US1] Create `app/services/embedded_conversations/reader/sign_in.rb` (R9), returning each state in the session contract. An existing account gives `connect_required` or `continue_on_forum` and is never linked. Set `account_limit_reached_at` when the limit is hit (depends on T032, T033)
- [X] T036 [US1] Create `app/jobs/regular/download_embed_reader_avatar.rb` and enqueue it from sign-in. Apply the avatar only under FR-012, and fetch it under the strict address policy. Rules: data-model.md `embed_reader_links.avatar_url`, data-model.md `embed_reader_links.avatar_upload_id`. Spec in `spec/jobs/download_embed_reader_avatar_spec.rb` (depends on T035)
- [X] T037 [US1] Create `lib/embedded_conversations/comment_guardian.rb` (R11), and make `NewPostManager#default_handler` in `lib/new_post_manager.rb` use `args[:guardian]` when present. Extend `spec/lib/new_post_manager_spec.rb`
- [X] T038 [US1] Create `app/services/embedded_conversations/comment/create.rb` with the checks in FR-018, recording an `embed_comments` row or, for a held comment, the host in the reviewable payload (depends on T037)
- [X] T039 [US1] Record the `embed_comments` row when a held comment is approved, in `app/models/reviewable_queued_post.rb`, and extend `spec/models/reviewable_queued_post_spec.rb` (depends on T038)
- [X] T040 [P] [US1] Create `app/services/embedded_conversations/comment/update.rb` with the version check, and `app/services/embedded_conversations/comment/destroy.rb` (depends on T037)
- [X] T041 [US1] Create `app/controllers/embed_readers_controller.rb` with session, comment, source and `started` actions, the common rules and rate limits in reader-api.md, and routes in `config/routes.rb` (R6). Until US3, a topic the reader can see but visitors cannot is answered with `members_only` (depends on T034, T035, T038, T040)
- [X] T042 [US1] Split `app/views/embed/comments.html.erb` into `app/views/embed/_comment_list.html.erb` and `app/views/embed/_comment_box.html.erb`. The box is hidden, empty, labelled, and has a live region for results. Render the page as anonymous for commenting hosts in `app/controllers/embed_controller.rb` (depends on T031, T034)
- [X] T043 [P] [US1] Update `public/javascripts/embed.js`: `readerToken`, `onSignIn`, `setReaderToken`, exact origin and source checks, and the messages in embed-script.md. Leave the existing resize and scroll handling as it is
- [X] T044 [US1] Update `frontend/discourse/scripts/js/embed-application.js`: receive the token, start the session, fill in the account name and edit controls, submit, edit, delete, keep the draft in `sessionStorage`, and report starts once per page load. Never store or log the token (depends on T041, T042, T043)
- [X] T045 [P] [US1] Style the comment box in `app/assets/stylesheets/embed.scss`, with visible focus and both colour schemes (depends on T042)
- [X] T046 [US1] Add `warnings` with `account_limit_reached` to `app/serializers/embedding_serializer.rb` and show it in `frontend/discourse/admin/templates/admin-embedding.gjs`, with its string in `config/locales/client.en.yml` and a case in `spec/requests/admin/embedding_controller_spec.rb` (depends on T035)

**Checkpoint**: New readers can comment. Existing members are asked to connect but cannot yet do so. Do not release.

---

## Phase 4: User Story 2 - Keep one forum identity (Priority: P1)

**Goal**: An existing member comments as their own account after approving the host once.

**Independent Test**: Use a token carrying an existing member's email, approve, and comment as that account. Repeat without approving and confirm the account is untouched.

### Tests for User Story 2

- [X] T047 [P] [US2] Service specs in `spec/services/embedded_conversations/connection/request_spec.rb`, `approve_spec.rb` and `remove_spec.rb` in the same directory: single use, expiry, reader id linked meanwhile, staged account by email only, and staff, suspended and inactive accounts refused
- [X] T048 [P] [US2] Request spec in `spec/requests/embed_connections_controller_spec.rb`: GET changes nothing, CSRF, framing refused, wrong account, page link not usable as the emailed secret, email limits across hosts, and removing only one's own connection
- [X] T049 [P] [US2] Security spec for SC-006 in `spec/requests/embedded_conversations/account_takeover_spec.rb`: a valid key with any email gives no link, post, username or forum session without approval
- [X] T050 [P] [US2] System spec in `spec/system/embedded_conversations/connect_account_spec.rb`: approval by button and by emailed link, then removal in preferences

### Implementation for User Story 2

- [X] T051 [US2] Add approval page, email, preferences and notice strings to `config/locales/server.en.yml` and `config/locales/client.en.yml`. The page names the host and says that a holder of its key could comment as the member (FR-008)
- [X] T052 [P] [US2] Create `app/services/embedded_conversations/connection/request.rb` (R10). Rules: data-model.md `embed_connection_requests.token_hash`, data-model.md `embed_connection_requests.expires_at`
- [X] T053 [P] [US2] Create `app/services/embedded_conversations/connection/approve.rb`: row lock, link created in the same transaction, staged account claimed through email. Rules: data-model.md `embed_connection_requests.consumed_at`, data-model.md `embed_reader_links.approved_at`
- [X] T054 [P] [US2] Create `app/services/embedded_conversations/connection/remove.rb`
- [X] T055 [US2] Add the approval email to `app/mailers/user_notifications.rb`, using the separate emailed secret. Rule: data-model.md `embed_connection_requests.email_token_hash` (depends on T051)
- [X] T056 [US2] Create `app/controllers/embed_connections_controller.rb` with the calls under "Connecting an account" in reader-api.md, add `POST /embed/reader/connections` to `app/controllers/embed_readers_controller.rb`, and add routes to `config/routes.rb` (depends on T052–T055)
- [X] T057 [US2] Build the approval page in `frontend/discourse/app/routes/embed-connection.js` and `frontend/discourse/app/templates/embed-connection.gjs`, with its route in `frontend/discourse/app/routes/app-route-map.js` (depends on T056)
- [X] T058 [US2] Show the connect and continue-on-forum prompts in `frontend/discourse/scripts/js/embed-application.js`, opening the page in a new tab and retrying the session when the reader returns (depends on T056)
- [X] T059 [P] [US2] List and remove connections in `frontend/discourse/app/templates/preferences/apps.gjs`, using a new `frontend/discourse/app/components/embed-connections.gjs`. The page must be reachable by members who have connections but no other apps. Test in `frontend/discourse/tests/integration/components/embed-connections-test.gjs` (depends on T056)
- [X] T060 [US2] Show the notice in D5: add `has_unreviewed_embed_connections` to `app/serializers/current_user_serializer.rb`, present only when true, and update `frontend/discourse/app/models/user.ts` and its type test in `frontend/discourse/type-tests/models/user-test.ts`. Render it in `frontend/discourse/app/components/embed-connections-notice.gjs`. Rule: data-model.md `embed_reader_links.acknowledged_at` (depends on T059)
- [X] T061 [P] [US2] Delete links and pending requests on merge, anonymise and delete (R19) in `app/services/user_merger.rb`, `app/services/user_anonymizer.rb` and `app/services/user_destroyer.rb`, extending the matching specs in `spec/services/`
- [X] T062 [P] [US2] Create `app/jobs/scheduled/clean_up_embed_connection_requests.rb` to remove expired and used rows daily, with `spec/jobs/clean_up_embed_connection_requests_spec.rb`

**Checkpoint**: Existing members keep one identity, and SC-006 is covered by specs.

---

## Phase 5: User Story 3 - Members-only comments stay members-only (Priority: P1)

**Goal**: Restricted comments reach only readers who can read the category. Everyone else gets the count and the teaser.

**Independent Test**: Load a restricted article as member, visitor and non-member in every order within a minute, and compare the responses.

### Tests for User Story 3

- [X] T063 [P] [US3] Security spec for SC-005 in `spec/requests/embedded_conversations/restricted_article_spec.rb`, with the anonymous cache on: every order of member, non-member and visitor, asserting on the full body, plus an article moved between public and private and a reader removed from the group
- [X] T064 [P] [US3] Extend `spec/requests/embed_controller_spec.rb`: teaser only for recorded articles, today's error for private messages and other topics, login-required forums, and `/embed/status` for a restricted article
- [X] T065 [P] [US3] System spec in `spec/system/embedded_conversations/restricted_article_spec.rb`: member view, visitor teaser and loss of access while the page is open

### Implementation for User Story 3

- [X] T066 [US3] Add teaser strings to `config/locales/server.en.yml` and create `app/views/embed/teaser.html.erb` with the count and message only, and no `<title>` or topic link
- [X] T067 [US3] Serve the teaser from `app/controllers/embed_controller.rb` for restricted articles of commenting hosts, skip the login redirect for those hosts on login-required forums, and report restricted topic ids in `status` (depends on T066)
- [X] T068 [US3] Add an uncached, per-request restricted list to `lib/embedded_conversations/comment_list.rb`, always excluding hidden and deleted posts, even for team members (FR-027)
- [X] T069 [US3] Return `comments_html` for restricted articles, and for the reader's own comment made in the last two minutes, from `app/controllers/embed_readers_controller.rb`. Replace the US1 stopgap and re-check access on every call (depends on T068)
- [X] T070 [US3] Swap between teaser and list in `frontend/discourse/scripts/js/embed-application.js`, clearing the list and box on `members_only` (depends on T067, T069)

**Checkpoint**: Release gate reached. Run quickstart scenarios 1 to 6 before any host goes live.

---

## Phase 6: User Story 4 - A host team sets up its own host (Priority: P2)

**Goal**: A non-staff team configures its host without an admin.

**Independent Test**: As a non-staff team member, configure a host end to end, then confirm that another host's page is inaccessible.

### Tests for User Story 4

- [X] T071 [P] [US4] Service specs in `spec/services/embed_hosts/`: `update_settings_spec.rb`, `generate_key_spec.rb`, `revoke_keys_spec.rb` and `change_team_spec.rb`, covering each row of the host team table under data-model.md State changes
- [X] T072 [P] [US4] Request spec in `spec/requests/embed_hosts_controller_spec.rb` for [host-api.md](./contracts/host-api.md): 404 for others and when off, 403 for each field a team cannot change, category choice based on the team group only, and a key returned once
- [X] T073 [P] [US4] Extend `spec/requests/admin/embeddable_hosts_controller_spec.rb`: team rules, `confirm_team_change`, and no key or address values in the log
- [X] T074 [P] [US4] System spec in `spec/system/embedded_conversations/host_page_spec.rb` with a page object in `spec/system/page_objects/pages/embed_host.rb`

### Implementation for User Story 4

- [X] T075 [US4] Add host page, admin and log action strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`, including advice to rotate the key when someone leaves the team
- [X] T076 [P] [US4] Create `lib/guardian/embed_host_guardian.rb` with `can_manage_embed_host?`, include it in `lib/guardian.rb`, and add `spec/lib/guardian/embed_host_guardian_spec.rb`
- [X] T077 [P] [US4] Add the seven staff log actions in data-model.md to `app/models/user_history.rb` and `app/services/staff_action_logger.rb`, all admin-only. Omit address values from `embeddable_host_update`. Extend `spec/services/staff_action_logger_spec.rb`
- [X] T078 [US4] Create `app/services/embed_hosts/generate_key.rb` and `app/services/embed_hosts/revoke_keys.rb`. Revoking raises data-model.md `embeddable_hosts.session_epoch` (depends on T076, T077)
- [X] T079 [US4] Create `app/services/embed_hosts/update_settings.rb` with the category rule. Changing the feed address clears the last feed result. Rules: data-model.md `embeddable_hosts.sign_in_url`, data-model.md `embeddable_hosts.feed_url`, data-model.md `embeddable_hosts.commenting_enabled` (depends on T076, T077)
- [X] T080 [US4] Create `app/services/embed_hosts/change_team.rb` and call it from `app/controllers/admin/embeddable_hosts_controller.rb` and on group deletion in `app/models/group.rb`. Rule: data-model.md `embeddable_hosts.team_group_id`. Extend `spec/models/group_spec.rb` (depends on T078)
- [X] T081 [US4] Create `app/controllers/embed_hosts_controller.rb` with show, update, key and categories actions, `app/serializers/embed_host_serializer.rb`, and routes in `config/routes.rb` (depends on T078, T079)
- [X] T082 [US4] Add the team to `app/serializers/embeddable_host_serializer.rb`, and `team_group_self_joinable` and `no_team_assigned` to `warnings` in `app/serializers/embedding_serializer.rb` (depends on T080)
- [X] T083 [US4] Add the team field, its change confirmation and the new warnings to `frontend/discourse/admin/components/admin-embedding-host-form.gjs`, `frontend/discourse/admin/components/embeddable-host.gjs` and `frontend/discourse/admin/templates/admin-embedding.gjs`. Extend `spec/system/admin_embeddable_hosts_spec.rb` (depends on T082)
- [X] T084 [US4] Add `embed_hosts` to `app/serializers/current_user_serializer.rb`, `frontend/discourse/app/models/user.ts` and its type test in `frontend/discourse/type-tests/models/user-test.ts`, loading the hosts in one query
- [X] T085 [US4] Build the host page with FormKit in `frontend/discourse/app/routes/embed-host.js`, `frontend/discourse/app/templates/embed-host.gjs` and `frontend/discourse/app/components/embed-host/`, with its route in `frontend/discourse/app/routes/app-route-map.js`. Sections: commenting, sign-in address, feed address, category, key controls, read-only intranet status. Test in `frontend/discourse/tests/acceptance/embed-hosts-test.js`, in a module named "Embed hosts" (depends on T081)
- [X] T086 [P] [US4] Style the host page in `app/assets/stylesheets/common/base/embed-host.scss` and import it in `app/assets/stylesheets/common/base/_index.scss` (depends on T085)
- [X] T087 [P] [US4] List the user's hosts under **Embedding** in `frontend/discourse/app/components/user-menu/profile-tab-content.gjs`, with a case in `frontend/discourse/tests/acceptance/user-menu-test.js` (depends on T084, T085)

**Checkpoint**: A team can run its host without an admin.

---

## Phase 7: User Story 5 - A host team moderates its comments (Priority: P2)

**Goal**: Host teams handle flags and moderate under their own articles only.

**Independent Test**: Flag a post in an article topic and one in an ordinary topic of the same category. A team member can see and act on only the first.

### Tests for User Story 5

- [X] T088 [P] [US5] Permission matrix for SC-012 in `spec/lib/guardian/embed_host_moderation_spec.rb`: every method in both tables of [permissions.md](./contracts/permissions.md), against own article, another host's article, ordinary topic in the same category, moved article, unreadable category, private message, silenced member and setting off
- [X] T089 [P] [US5] Extend `spec/models/reviewable_spec.rb`, `spec/jobs/notify_reviewable_spec.rb` and `spec/models/reviewable_claimed_topic_spec.rb`: only the three allowed types, own articles only, and unaffected category moderation groups
- [X] T090 [P] [US5] Extend `spec/lib/post_merger_spec.rb` and `spec/lib/post_action_creator_spec.rb`: no merging, and `take_action` on own articles only
- [X] T091 [P] [US5] System spec in `spec/system/embedded_conversations/moderate_spec.rb`: handle a flag, hide, delete, close, pin and unlist, with no email or IP address in the page or JSON

### Implementation for User Story 5

- [X] T092 [US5] Add `can_moderate_embed_article?` and an equivalent SQL scope for lists to `lib/guardian/embed_host_guardian.rb`. Avoid a query per post
- [X] T093 [US5] Grant the topic rights in `lib/guardian/topic_guardian.rb`: `can_review_topic?`, `can_moderate_topic?`, `can_toggle_topic_visibility?`, and separate methods in place of the `can_close_topic?`, `can_open_topic?` and `can_pin_unpin_topic?` aliases. Leave the other aliases and `is_category_group_moderator?` alone (depends on T092)
- [X] T094 [US5] Grant the post rights listed in permissions.md in `lib/guardian/post_guardian.rb`. Pass the topic to `can_see_deleted_posts?` from its callers in `lib/topic_view.rb`, `app/controllers/nested_topics_controller.rb` and `lib/nested_replies/post_tree_serializer.rb` (depends on T092)
- [X] T095 [US5] Update `include_can_close_topic?` in `app/serializers/topic_view_details_serializer.rb` so the client offers closing without also offering archiving, splitting or staff notes, with cases in `spec/serializers/topic_view_details_serializer_spec.rb` (depends on T093)
- [X] T096 [US5] Keep the rights in "Not granted" closed where code relies on `can_moderate_topic?`: `lib/post_merger.rb`, `plugins/discourse-ai/lib/agents/tools/set_topic_timer.rb` and `plugins/discourse-ai/lib/agents/tools/set_slow_mode.rb` (D4), with cases in those tools' existing specs. Also check the callers in `app/controllers/posts_controller.rb` and `lib/discourse_mcp/tools/moderation.rb` (depends on T093)
- [X] T097 [US5] Extend `viewable_by` and `notify_users` in `app/models/reviewable.rb`, `can_see_review_queue?` in `lib/guardian/user_guardian.rb`, and `publish_change` in `app/models/reviewable_claimed_topic.rb` (depends on T092)
- [X] T098 [US5] Notify host teams in `app/jobs/regular/notify_reviewable.rb`, and check that `app/jobs/regular/refresh_users_reviewable_counts.rb` counts correctly for them (depends on T097)
- [X] T099 [P] [US5] Withhold editable fields from host teams in `app/models/reviewable_queued_post.rb`, and hide "agree and edit" unless `can_edit_post?` in `app/models/reviewable_flagged_post.rb`, with cases in their model specs (depends on T092)
- [X] T100 [US5] Allow `take_action` for host articles in `lib/post_action_creator.rb`, and show only the plain hide option, without suspend or silence, in `frontend/discourse/app/components/modal/flag.gjs`. Extend `frontend/discourse/tests/acceptance/flag-post-test.js` (depends on T093)

**Checkpoint**: Teams moderate their own articles and nothing else.

---

## Phase 8: User Story 6 - New articles open for comments automatically (Priority: P2)

**Goal**: New feed entries get topics without a first visit, and the host page explains the last check.

**Independent Test**: Point a host at a feed with new, changed, foreign and malformed entries, and check the topics and status.

### Tests for User Story 6

- [X] T101 [P] [US6] Spec for parsing in `spec/lib/embedded_conversations/feed_document_spec.rb`: RSS 2.0, Atom 1.0, sitemap, sitemap index, declared entities, external references, malformed XML and odd encodings, with fixtures in `spec/fixtures/embed_feeds/`
- [X] T102 [P] [US6] Spec for checks in `spec/jobs/check_embed_feed_spec.rb`: create, update, unchanged entry making no request, another host's entry, a link that redirects to another host, compressed content over 5 MB, timeout, over 100 new entries, a redirect to a private address, and a simultaneous first visit
- [X] T103 [P] [US6] Spec for scheduling in `spec/jobs/enqueue_embed_feed_checks_spec.rb`: due hosts claimed once, slow hosts not delaying others, setting off

### Implementation for User Story 6

- [X] T104 [P] [US6] Create `lib/embedded_conversations/feed_document.rb` (R14) with safe parsing and one digest per entry. Rule: data-model.md `topic_embeds.source_digest`
- [X] T105 [US6] Take one mutex on the normalised address in `lib/topic_retriever.rb` for both first visits and feed checks, checking again for an existing topic once inside. Extend `spec/lib/topic_retriever_spec.rb`
- [X] T106 [US6] Create `app/jobs/regular/check_embed_feed.rb` with the limits in R14, importing through `TopicEmbed.import` into the host's category and saving the result. Rules: data-model.md `embeddable_host_feed_checks.status`, data-model.md `embeddable_host_feed_checks.response_excerpt` (depends on T104, T105)
- [X] T107 [US6] Create `app/jobs/scheduled/enqueue_embed_feed_checks.rb`, claiming due hosts in one update. Rule: data-model.md `embeddable_host_feed_checks.next_check_at` (depends on T106)
- [X] T108 [US6] Apply the address policy to article fetches in `app/models/topic_embed.rb`, and to images in the article's first post only in `app/jobs/regular/pull_hotlinked_images.rb`. Extend `spec/models/topic_embed_spec.rb` and `spec/jobs/pull_hotlinked_images_spec.rb`, including an unconfigured host that keeps today's behaviour (D2)
- [X] T109 [US6] Add the last check to `app/serializers/embed_host_serializer.rb` and show it as plain text in `frontend/discourse/app/components/embed-host/feed-status.gjs`, with status strings in `config/locales/client.en.yml` and a markup-injection case in `frontend/discourse/tests/integration/components/embed-host/feed-status-test.gjs` (depends on T106 and US4's T085)

**Checkpoint**: Feed articles open for comments within the configured interval.

---

## Phase 9: User Story 7 - Continue on the forum (Priority: P3)

**Goal**: **Open full discussion** leads to the topic, signed in as the linked account after proof.

**Independent Test**: Click through in a browser with no forum session, confirm by email, land signed in on the topic, then repeat with no further step.

### Tests for User Story 7

- [X] T110 [P] [US7] Request spec in `spec/requests/embed_continuations_controller_spec.rb`: single use, five-minute expiry, same account, different account, no session, restricted topic, no session ever created from a token, session or key, and local email login off
- [X] T111 [P] [US7] System spec in `spec/system/embedded_conversations/continue_spec.rb`: emailed link opened in another browser, second factor, and the different-account notice

### Implementation for User Story 7

- [X] T112 [US7] Add prompt and notice strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [X] T113 [US7] Create `lib/embedded_conversations/continue_reference.rb`, holding topic, user and link ids in Redis, read and deleted atomically, with `spec/lib/embedded_conversations/continue_reference_spec.rb` (R13)
- [X] T114 [US7] Create `app/controllers/embed_continuations_controller.rb`, add `continue` to `app/controllers/embed_readers_controller.rb`, and add routes to `config/routes.rb`. Record data-model.md `embed_reader_links.last_continued_at` when the browser is already signed in to the linked account (depends on T113)
- [X] T115 [US7] Carry a topic id through the emailed login link in `app/mailers/user_notifications.rb`, `app/controllers/session_controller.rb` and `frontend/discourse/app/routes/email-login.js`. Build the destination on the server from the id, never from a passed address. Record `last_continued_at` here too, once the suggested account has signed in, by either sign-in route. Extend `spec/requests/session_controller_spec.rb` (depends on T114)
- [X] T116 [US7] Show the sign-in prompt and different-account notice in `frontend/discourse/app/components/embed-continue-prompt.gjs`, on the topic page and, for topics that are not public, the login page (depends on T112, T114)
- [X] T117 [US7] Add **Open full discussion** for signed-in readers as a form posting to a new tab, in `app/views/embed/_comment_box.html.erb` and `frontend/discourse/scripts/js/embed-application.js` (depends on T114)

**Checkpoint**: Readers can move to the forum, and a host key never yields a forum session.

---

## Phase 10: User Story 8 - An intranet blog (Priority: P3)

**Goal**: On installations that permit it, an admin lets one host's content be read from the private network.

**Independent Test**: Mark a host that resolves to a private address, confirm its articles are imported, and confirm that other private addresses stay unreachable.

### Tests for User Story 8

- [X] T118 [P] [US8] Extend `spec/lib/embedded_conversations/address_policy_spec.rb` for intranet hosts: own name and port allowed; other private host, other port, loopback, the forum's own addresses, metadata and `blocked_ip_blocks` refused, at every redirect and connection; a stored mark with the global setting off has no effect
- [X] T119 [P] [US8] Extend `spec/requests/admin/embeddable_hosts_controller_spec.rb` and `spec/requests/embed_hosts_controller_spec.rb`: 403 when not permitted by the operator, and no route by which a team can change the mark

### Implementation for User Story 8

- [X] T120 [US8] Add `allow_intranet_embeddable_hosts` to `config/global_settings.yml`. Its default is given under "Settings" in data-model.md
- [X] T121 [US8] Add the intranet exception to `lib/embedded_conversations/address_policy.rb` (R15). It must cover feed, article, article image and avatar fetches, and never addresses in readers' comments (depends on T120)
- [X] T122 [US8] Accept and log `intranet` in `app/controllers/admin/embeddable_hosts_controller.rb`, and add `can_use_intranet_hosts` to `app/serializers/embedding_serializer.rb` and the field to `app/serializers/embeddable_host_serializer.rb`. Rule: data-model.md `embeddable_hosts.intranet` (depends on T120)
- [X] T123 [US8] Show the option only when permitted in `frontend/discourse/admin/components/admin-embedding-host-form.gjs`, with strings in `config/locales/client.en.yml` and a case in `spec/system/admin_embeddable_hosts_spec.rb` (depends on T122)
- [X] T124 [P] [US8] Add `http://` frame ancestors for effective intranet hosts in `cached_frame_ancestor_urls` in `app/models/embeddable_host.rb`, with a case in `spec/lib/content_security_policy_spec.rb` (depends on T120)

**Checkpoint**: Intranet blogs work without opening the rest of the network.

---

## Phase 11: User Story 9 - See who takes part (Priority: P3)

**Goal**: Teams see activity and download a commenter list without members' contact details.

**Independent Test**: Download the list for a host with new, existing and forum-only commenters, and inspect every column.

### Tests for User Story 9

- [X] T125 [P] [US9] Spec in `spec/lib/embedded_conversations/commenter_report_spec.rb`: which comments count, unreadable articles left out, several reader ids for one member, blank reader id for forum-only commenters and removed links, and a constant number of queries
- [X] T126 [P] [US9] Extend `spec/requests/embed_hosts_controller_spec.rb` for the CSV: exact columns, 366-day limit, formula characters, access and the log entry

### Implementation for User Story 9

- [X] T127 [US9] Create `lib/embedded_conversations/commenter_report.rb` with the 30-day totals and commenter rows defined in host-api.md. Totals use data-model.md `embed_reader_links.last_seen_at` and data-model.md `embed_reader_links.last_continued_at`
- [X] T128 [US9] Add the report to `show` and a streamed `commenters` action to `app/controllers/embed_hosts_controller.rb`, with its route in `config/routes.rb` (R18). Log each download (depends on T127)
- [X] T129 [US9] Show the report with `d-table` and a period picker for the download in `frontend/discourse/app/components/embed-host/report.gjs`, with strings in `config/locales/client.en.yml` and a case in `frontend/discourse/tests/acceptance/embed-hosts-test.js` (depends on T128)

**Checkpoint**: All user stories are complete.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Release readiness

- [X] T130 [P] Write the host integration guide in `docs/developer-guides/docs/06-general-guides/06-embedded-conversations.md`. Open with the warning against caching pages that contain a token, then cover tokens with an example, page options, warning codes, key rotation and referrer policy
- [X] T131 [P] Add the notice in D6 in `app/services/problem_check/embed_hosts_without_team.rb`, register it in `app/models/problem_check.rb`, add its string to `config/locales/server.en.yml`, and test it in `spec/services/problem_check/embed_hosts_without_team_spec.rb`
- [X] T132 [P] Privacy spec for SC-011 in `spec/requests/embedded_conversations/host_team_privacy_spec.rb`: search every host team response, the CSV, review queue JSON and staff log entries for member emails and IP addresses
- [X] T133 [P] Switch-off spec for FR-057 in `spec/requests/embedded_conversations/feature_off_spec.rb`: configure everything, turn the setting off, and check that tokens, sessions, host pages, team rights and jobs stop while settings remain
- [X] T134 [P] Write a load script in `script/benchmarks/embedded_conversations/bench.rb` for the "Load" item in quickstart.md. It must report list renders per minute and 95th percentile times for the page and the session call
- [X] T135 Run the load script against a production-mode instance and record the results for SC-003 and SC-004 in `specs/001-embedded-conversations/quickstart.md`. If no suitable instance is available, record that it was not run (depends on T134)
- [ ] T136 Run all 13 scenarios in `specs/001-embedded-conversations/quickstart.md`, including scenarios 1, 3 and 7 by keyboard and with a screen reader. List any that could not be run. **Open**: only automated browser and request specs were run. `quickstart.md` lists what still needs a person
- [X] T137 Run the automated checks in `specs/001-embedded-conversations/quickstart.md` and the existing embed specs, then `bin/lint --fix` on the changed files and `pnpm lint:types`
- [ ] T138 Compare the provisional names in `lib/embedded_conversations.rb`, `config/site_settings.yml`, `public/javascripts/embed.js` and `app/models/user_history.rb` with the PRD (R16) and rename where they differ. This needs the PRD, which is not in the repository; without it, leave the task open and report it as blocking release. **Open, blocks release**: the PRD was not available

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ─┐
                              ├─► US3 ─┴─► first release possible
                              ├─► US7
                              └─► US9 (also needs US4)
         Foundational ─► US4 ─┬─► US8 (also needs US6)
                      ├─► US5 │
                      └─► US6 ┴─► T109 (feed status on the host page)
All wanted stories ─► Polish
```

### User story dependencies

| Story | Needs | Notes |
|---|---|---|
| US1 (P1) | Foundational | |
| US2 (P1) | US1 | Extends the reader controller and page script |
| US3 (P1) | US1 | Independent of US2, but both edit `embed_readers_controller.rb` and `embed-application.js` |
| US4 (P2) | Foundational | |
| US5 (P2) | Foundational | T092 extends the guardian file made in T076. If US5 starts first, create that file there. |
| US6 (P2) | Foundational | Only T109 needs US4 |
| US7 (P3) | US1 | US2 is needed to continue as an existing member |
| US8 (P3) | US4, US6 | Uses the admin form, host page and fetch paths |
| US9 (P3) | US1, US4 | The share of readers who continued stays at zero until US7 |

### Within each user story

- Tests first, then strings, library code, services, controllers and interface.
- `config/routes.rb`, the locale files, `embed_readers_controller.rb`, `embed-application.js`, `embedding_serializer.rb` and `current_user_serializer.rb` are shared by several stories. Merge those edits one at a time when stories run in parallel.

### Parallel opportunities

- **Foundational**: T010 to T014 after T007. The address policy (T022, T023) is independent of the schema.
- **After Foundational**: US1, US4, US5 and US6 can be developed at the same time.
- **After US1**: US2, US3 and US7, with care over the shared files above.
- **In each story**: all test tasks marked [P].

---

## Parallel Examples

```bash
# User Story 1: T024 to T030 together, then
Task: "Create lib/embedded_conversations/reader_token.rb"        # T032
Task: "Create lib/embedded_conversations/session.rb"             # T033
Task: "Create lib/embedded_conversations/comment_list.rb"        # T034
Task: "Update public/javascripts/embed.js"                       # T043

# User Story 2: T047 to T050 together, then
Task: "Create connection/request.rb"                             # T052
Task: "Create connection/approve.rb"                             # T053
Task: "Create connection/remove.rb"                              # T054
Task: "Delete links on merge, anonymise and delete"              # T061
Task: "Create clean_up_embed_connection_requests.rb"             # T062

# User Story 3: T063 to T065 together. Implementation is mostly sequential.

# User Story 4: T071 to T074 together, then
Task: "Create lib/guardian/embed_host_guardian.rb"               # T076
Task: "Add staff log actions"                                    # T077

# User Story 5: T088 to T091 together, then after T092
Task: "Extend topic_guardian.rb"                                 # T093
Task: "Limit reviewable editing"                                 # T099

# User Story 6: T101 to T103 together, then
Task: "Create feed_document.rb"                                  # T104
Task: "Share the mutex in topic_retriever.rb"                    # T105

# User Story 7: T110 and T111 together
# User Story 8: T118 and T119 together, then T121, T122 and T124 after T120
# User Story 9: T125 and T126 together
```

---

## Implementation Strategy

### MVP first

1. Complete Setup, Foundational and User Story 1.
2. **Stop and validate** with US1's independent test. This is a demonstration on a test site, not a release.
3. Complete User Stories 2 and 3, then run quickstart scenarios 1 to 6. This is the first releasable version, with hosts configured by an admin from the console.

### Incremental delivery

1. **US4 and US5** together let teams run and moderate their hosts.
2. **US6** removes the wait for a first visit.
3. **US7, US8 and US9** follow in any order that respects the table above.
4. **Polish** comes before general availability. T132 and T133 are worth running as soon as US5 is done.

### Decisions needed from people

The questions under "Needs confirmation" in [plan.md](./plan.md) stay open. None blocks starting. The spec's departures from the PRD should be settled before US1 is built, the login-required teaser before US3, and the PRD names before the first host integrates.

---

## Notes

- Commit after each task or logical group.
- Stop at any checkpoint to validate the story on its own.
- If a task needs a change to the JSON:API Kit, stop and follow the rule in `CLAUDE.md`. None is expected.
