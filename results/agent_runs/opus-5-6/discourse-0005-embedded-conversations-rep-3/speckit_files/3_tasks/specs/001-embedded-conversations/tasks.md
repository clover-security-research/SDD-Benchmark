# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan names RSpec and QUnit coverage and lists a required proof for each of its highest risks, and SC-005 and SC-006 are defined by testing. Write each story's tests first and confirm they fail.

**Organization**: Tasks are grouped by user story. US1, US2 and US3 are separate phases and can be tested separately, but **must be switched on together**: commenting without account confirmation or the members-only teaser is unsafe (plan, Delivery Order).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task in the same phase)
- **[Story]**: The user story the task serves
- `R1` to `R19` are decisions in research.md; `FR-` and `SC-` numbers are in spec.md
- `data-model.md` `Entity.field` is the canonical definition of that field's type and constraints. Tasks cite it and do not repeat it

## Conventions for every task

- Load the matching skill in `.skills/` first: `discourse-migration`, `discourse-service-authoring`, `discourse-site-settings`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-writing-typescript`
- Add the strings a task needs to `config/locales/client.en.yml` or `config/locales/server.en.yml` in that task: sentence case, with placeholders
- With `embed_conversations_enabled` off, new endpoints return 404, new guardian methods return false without a query, and existing behaviour is unchanged (FR-049)
- Never put a token, key, session or emailed link value in a log line, exception message or staff log entry (FR-017)
- Tasks that edit the same shared file (`config/routes.rb`, the locale files, `lib/guardian/*.rb`, `db/structure.sql`) must not be run at the same time, even across stories

---

## Phase 1: Setup

**Purpose**: Dependency, settings and log protection

- [ ] T001 Declare `jwt` (3.3, already locked) as a direct dependency in `Gemfile` and update `Gemfile.lock` without changing any resolved version (R1)
- [ ] T002 Add the settings in `data-model.md` "Site settings (area `embedding`)", except `embed_approved_internal_addresses` (T022), to the `embedding` section of `config/site_settings.yml`, with descriptions in `config/locales/server.en.yml`. Expose only `embed_conversations_enabled` to the client
- [ ] T003 [P] Add `reader_token` and `ticket` to `config/initializers/filter_parameter_logging.rb`, and add a case to `spec/requests/embed_controller_spec.rb` proving the `Discourse-Embed-Session` header and `reader_token` are absent from logged request data

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, article-to-host assignment, address policy and guardian predicates used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema

Run these in order; each updates `db/structure.sql`.

- [ ] T004 Generate a migration in `db/migrate/` adding the new `embeddable_hosts` columns: `data-model.md` `EmbeddableHost.team_group_id`, `EmbeddableHost.commenting_enabled`, `EmbeddableHost.sign_in_url`, `EmbeddableHost.feed_url`, `EmbeddableHost.intranet`, `EmbeddableHost.embed_session_epoch`, `EmbeddableHost.feed_checked_at`, `EmbeddableHost.feed_http_status`, `EmbeddableHost.feed_entry_count`, `EmbeddableHost.feed_error` and `EmbeddableHost.feed_response_excerpt`
- [ ] T005 Generate migrations in `db/migrate/` adding `data-model.md` `TopicEmbed.embeddable_host_id` to `topic_embeds`, with its index created concurrently in a separate migration
- [ ] T006 Generate migrations in `db/migrate/` creating three tables with their unique and partial indexes: `embeddable_host_keys` (`data-model.md` `EmbeddableHostKey.embeddable_host_id`, `EmbeddableHostKey.public_id`, `EmbeddableHostKey.encrypted_secret`, `EmbeddableHostKey.created_by_id`, `EmbeddableHostKey.expires_at`); `embed_reader_links` (`data-model.md` `EmbedReaderLink.embeddable_host_id`, `EmbedReaderLink.user_id`, `EmbedReaderLink.external_id`, `EmbedReaderLink.host_created`, `EmbedReaderLink.approved_at`, `EmbedReaderLink.approved_for_all_hosts`, `EmbedReaderLink.suspended_at`, `EmbedReaderLink.last_avatar_url`, `EmbedReaderLink.last_signed_in_at`, `EmbedReaderLink.last_continued_at`); `embed_created_accounts` (`data-model.md` `EmbedCreatedAccount.user_id`, `EmbedCreatedAccount.embeddable_host_id`, `EmbedCreatedAccount.host_name`, `EmbedCreatedAccount.ownership_proven_at`)
- [ ] T007 Generate migrations in `db/migrate/` creating two tables with their indexes: `embed_comments` (`data-model.md` `EmbedComment.post_id`, `EmbedComment.embeddable_host_id`, `EmbedComment.embed_reader_link_id`, `EmbedComment.host_name`); `embeddable_host_feed_entries` (`data-model.md` `EmbeddableHostFeedEntry.embeddable_host_id`, `EmbeddableHostFeedEntry.url_hash`, `EmbeddableHostFeedEntry.fingerprint`, `EmbeddableHostFeedEntry.last_seen_at`, `EmbeddableHostFeedEntry.failed_attempts`)

### Tests

- [ ] T008 [P] Write model specs in `spec/models/embeddable_host_key_spec.rb`, `spec/models/embed_reader_link_spec.rb`, `spec/models/embed_created_account_spec.rb` and `spec/models/embed_comment_spec.rb`: uniqueness, exact comparison of the reader id, the *usable* rule, secret encryption, and an undecryptable secret treated as no key (R2)
- [ ] T009 [P] Write specs in `spec/models/embeddable_host_spec.rb`, `spec/models/topic_embed_spec.rb`, `spec/jobs/assign_topic_embed_hosts_spec.rb` and `spec/lib/embed_conversations/article_spec.rb`: lowest id wins for overlapping entries; assignment on import and on host create, change and delete; strict match before a case-insensitive match that must be unique (R7); messages, deleted embeds and other hosts' topics are not the host's articles
- [ ] T010 [P] Write specs in `spec/lib/embed_conversations/address_policy_spec.rb`, `spec/lib/final_destination_spec.rb`, `spec/lib/final_destination/http_spec.rb` and `spec/lib/validators/embed_approved_internal_addresses_validator_spec.rb`: every always-refused address in R14, redirect to an unapproved address, DNS rebinding between validation and connection, IPv6 and IPv4-mapped forms, exact port match, policy restored after an exception, and no change when no policy is set
- [ ] T011 [P] Write `spec/lib/guardian/embed_guardian_spec.rb` for the T023 predicates: member, former member, admin, moderator, other host, article the member cannot see, deleted host, and no queries with the feature off

### Implementation

- [ ] T012 [P] Create `app/models/embeddable_host_key.rb`: encrypt with a key derived from `secret_key_base` (R2), scopes for current and previous-within-grace, and no serialization of the secret. Implements `data-model.md` `EmbeddableHostKey.public_id`, `EmbeddableHostKey.encrypted_secret` and `EmbeddableHostKey.expires_at`
- [ ] T013 [P] Create `app/models/embed_reader_link.rb` and `app/models/embed_created_account.rb`, enforcing `data-model.md` `EmbedReaderLink.external_id`, `EmbedReaderLink.last_avatar_url` and `EmbedCreatedAccount.user_id`; add the *usable* predicate and scope
- [ ] T014 [P] Create `app/models/embed_comment.rb` and `app/models/embeddable_host_feed_entry.rb`, enforcing `data-model.md` `EmbedComment.post_id`, `EmbeddableHostFeedEntry.url_hash` and `EmbeddableHostFeedEntry.failed_attempts`
- [ ] T015 Extend `app/models/embeddable_host.rb`: associations; validation of `data-model.md` `EmbeddableHost.sign_in_url` and `EmbeddableHost.feed_url`; `sign_in_active?` and `commenting_active?`; the "On delete" behaviour in data-model.md; and `order(:id)` in `record_for_url`. Add matching associations to `app/models/user.rb`, `app/models/group.rb` (null `EmbeddableHost.team_group_id` when the group is deleted) and `app/models/topic_embed.rb` (depends on T012, T013, T014)
- [ ] T016 Add fabricators for the five new models in `spec/fabricators/`, and extend `spec/fabricators/embeddable_host_fabricator.rb` and `spec/fabricators/topic_embed_fabricator.rb` with a host that has a key, commenting on and an assigned article (depends on T015)
- [ ] T017 Set `TopicEmbed.embeddable_host_id` in `TopicEmbed.import` in `app/models/topic_embed.rb`, matching the original address before it is normalized (depends on T015)
- [ ] T018 Create `app/jobs/regular/assign_topic_embed_hosts.rb` and `app/jobs/onceoff/assign_all_topic_embed_hosts.rb`, processing rows in batches; enqueue the regular job from `app/models/embeddable_host.rb` after a host is created, deleted, or its address or allowed paths change (depends on T015)
- [ ] T019 Create `lib/embed_conversations/article.rb`: find a topic from `embed_url` or `topic_id` and return it only if it is an article of the given host, with one identical "not found" result otherwise (FR-019) (depends on T015)
- [ ] T020 Create `lib/embed_conversations/address_policy.rb` with the per-host decision and the always-refused list in R14. Before the intranet story it refuses every internal address unless the host has `EmbeddableHost.intranet` set and the exact address is approved
- [ ] T021 Add `FinalDestination.with_address_policy` to `lib/final_destination.rb`, following `with_url_policy`, and consult it for each hop there and for the resolved IP at connection in `lib/final_destination/http.rb` and `lib/final_destination/ssrf_detector.rb`. Under a policy, `allowed_internal_hosts` does not bypass it. TLS checks stay unchanged (depends on T020)
- [ ] T022 Create `lib/validators/embed_approved_internal_addresses_validator.rb` and add `embed_approved_internal_addresses` (see `data-model.md` "Site settings") to `config/site_settings.yml`, refusing always-refused addresses with an explanatory message (depends on T020)
- [ ] T023 Create `lib/guardian/embed_guardian.rb`, include it in `lib/guardian.rb`, and define `can_manage_embed_host?(host)` (admin or current team member) and `can_moderate_embed_article?(topic)` (R12). Load the member's host ids once per guardian. Do **not** use the second predicate anywhere yet; US5 does that
- [ ] T024 Append the actions in `data-model.md` "Staff action log" to `app/models/user_history.rb` as staff-visible actions, with labels in `config/locales/client.en.yml` and a logging method in `app/services/staff_action_logger.rb` that takes changed field names and values and rejects key material

**Checkpoint**: Migrations run, existing embed specs pass unchanged, and existing articles have a host

---

## Phase 3: User Story 1 - Comment under the article (Priority: P1) 🎯 MVP

**Goal**: A reader signed in on the host site comments inside the embed under a forum account

**Independent Test**: With one host that has a key and commenting on, load an article with a valid token for a reader new to the forum, post a comment, and see it in the embed and in the topic

**Safe state on its own**: a token matching an existing account returns `confirmation_required` with no session, and a restricted article is refused with no details. US2 and US3 add the next step for each.

### Tests for User Story 1 ⚠️

- [ ] T025 [P] [US1] Write `spec/lib/embed_conversations/reader_token_spec.rb` covering every rule in `contracts/reader-token.md`: `alg` other than HS256 (including `none`), unknown `kid`, previous key inside and outside its hour, leeway, lifetime over the setting, wrong host, two entries sharing a host name, size limit
- [ ] T026 [P] [US1] Write `spec/lib/embed_conversations/session_spec.rb`: expiry equals the token's, and removed link, suspended link, raised epoch, deleted host and feature off each end the session (R3)
- [ ] T027 [P] [US1] Write `spec/lib/embed_reader_guardian_spec.rb` using admin, moderator, category moderator and trust level 4 accounts: no elevated powers, category reply permission waived only on that host's articles, and closed, archived, deleted and message topics refused (FR-012, FR-020)
- [ ] T028 [P] [US1] Add cases to `spec/lib/topic_view_spec.rb` and `spec/lib/new_post_manager_spec.rb` for a supplied guardian: watched words, category review and approval queues apply to a staff account in the embed, and a comment held in a category the reader cannot reply in queues instead of failing (R8)
- [ ] T029 [P] [US1] Write `spec/services/embed_conversations/sign_in_reader_spec.rb`: new account, existing link, email changed later, every closed-registration case in R9, staff approval still required, and simultaneous first visits giving one account and one link. For matching staff, staged, inactive and secondary-email accounts: confirmation required and nothing created (SC-006)
- [ ] T030 [P] [US1] Add cases to `spec/models/user_spec.rb` and `spec/jobs/automatic_group_membership_spec.rb`: a host-created account is not admitted to an email-domain group on creation or by the job, and stays unconfirmed after its link or host is deleted (FR-008)
- [ ] T031 [P] [US1] Write `spec/services/embed_conversations/create_comment_spec.rb`, `update_comment_spec.rb` and `delete_comment_spec.rb` in the same directory: trust level, slow mode, silenced and suspended accounts, watched words, held comments, edit window, another reader's comment, and edit conflict
- [ ] T032 [P] [US1] Write `spec/services/embed_conversations/rotate_key_spec.rb` and `spec/services/embed_conversations/update_host_settings_spec.rb`: secret returned once, one current key, grace hour, a second rotation within the hour, team-editable fields only, log entries without the key
- [ ] T033 [P] [US1] Write `spec/requests/embed_conversations_controller_spec.rb` for section 1 of `contracts/http-api.md`: each status and code, forum cookies ignored, `no-store, private` on every response including errors, identical 404 for foreign and missing topics, rate limits, and 404 with the feature off
- [ ] T034 [P] [US1] Write `spec/requests/embedding_hosts_controller_spec.rb` for show, update and key generation: admin allowed, others get 404, unknown fields refused, and the key absent from every later response
- [ ] T035 [P] [US1] Write `spec/system/embed_conversations_spec.rb` with a host page on a second origin: comment, edit and delete; sign-in button by URL and by `onSignIn`; an expired session asking for one new token; failed submission keeping its text; and messages from a wrong origin or window ignored

### Implementation for User Story 1

#### Tokens, sessions and permissions

- [ ] T036 [P] [US1] Create `lib/embed_conversations/reader_token.rb`, verifying in the order given in `contracts/reader-token.md` and counting refusals by reason per host in Redis. Callers learn only that the token was refused
- [ ] T037 [P] [US1] Create `lib/embed_conversations/session.rb` to issue and read the signed session, checking it against `data-model.md` `EmbeddableHost.embed_session_epoch` and reloading host and link each time (R3)
- [ ] T038 [P] [US1] Create `lib/embed_reader_guardian.rb` (R8). Include the checks that read trust level or staff status from the user instead of a guardian method
- [ ] T039 [US1] Accept a `:guardian` option in `lib/topic_view.rb`; the default stays `Guardian.new(@user)`
- [ ] T040 [US1] Use a supplied guardian throughout `lib/new_post_manager.rb`, including `exempt_user?` and the validation in `enqueue`, and check that `lib/post_creator.rb` and `lib/post_revisor.rb` pass theirs to everything they call (R8)

#### Accounts

- [ ] T041 [US1] Make `User#email_confirmed?` in `app/models/user.rb` return false while the account has an `EmbedCreatedAccount` without `data-model.md` `EmbedCreatedAccount.ownership_proven_at`, and check every caller for changed behaviour (R9 rule 1)
- [ ] T042 [US1] Import the token's avatar through `app/jobs/regular/download_avatar_from_url.rb` under the host's address policy, only for accounts this host created and only until the reader sets their own (FR-011). Compare with `data-model.md` `EmbedReaderLink.last_avatar_url`
- [ ] T043 [US1] Create `app/services/embed_conversations/sign_in_reader.rb` (R9): find the link, create an account under a `DistributedMutex`, or require confirmation. Write `data-model.md` `EmbedReaderLink.external_id`, `EmbedReaderLink.host_created` and `EmbedReaderLink.last_signed_in_at`, and `EmbedCreatedAccount.host_name` (depends on T036, T037, T041, T042)

#### Comments

- [ ] T044 [US1] Create `app/services/embed_conversations/create_comment.rb`: re-check article, access, topic state and `embed_comment_box_min_trust_level`, then post through `NewPostManager` with the reader guardian. Record `data-model.md` `EmbedComment.host_name` and `EmbedComment.embed_reader_link_id` with the post; for a held comment, carry the ids in the payload and record them on approval in `app/models/reviewable_queued_post.rb` (R16) (depends on T038, T040, T019)
- [ ] T045 [US1] Create `app/services/embed_conversations/update_comment.rb` using `PostRevisor` and the reader guardian, refusing a change when `original_text` differs (depends on T038)
- [ ] T046 [US1] Create `app/services/embed_conversations/delete_comment.rb` using `PostDestroyer`; accept a `:guardian` option in `lib/post_destroyer.rb` so a staff account deletes with a reader's powers only (depends on T038)

#### Endpoints and embed

- [ ] T047 [US1] Extract `app/views/embed/_comments.html.erb` from `app/views/embed/comments.html.erb` with no change to today's output, and create `app/views/embed/_comment_box.html.erb`: "Commenting as", the new-account notice of FR-004, the unavailable and pending messages, and accessible labels and status announcements. Style in `app/assets/stylesheets/embed.scss`
- [ ] T048 [US1] Create `app/controllers/embed_conversations_controller.rb` and its routes in `config/routes.rb` for section 1 of `contracts/http-api.md`. Authenticate only by `Discourse-Embed-Session`, never `current_user`; skip CSRF and the login-required redirect; send `no-store, private`; apply the three hidden per-host limits and a per-reader comment limit. Render a new comment that falls outside `embed_post_limit` after the "more replies" marker (R17) (depends on T043, T044, T045, T046, T039, T047)
- [ ] T049 [US1] In `app/controllers/embed_controller.rb` and `app/views/embed/comments.html.erb`, for a host with commenting active, add the public host data the script needs (exact origin per `contracts/embed-messages.md`, sign-in URL) and the hidden **Sign in to comment** button. Other hosts get today's page unchanged
- [ ] T050 [US1] Update `public/javascripts/embed.js` to the host page side of `contracts/embed-messages.md`: `readerToken` and `onSignIn`, exact `event.origin` and `event.source` checks for all messages including resize and scroll, and an exact `targetOrigin`
- [ ] T051 [US1] Create `frontend/discourse/scripts/js/embed-conversation.js`, loaded from `app/views/layouts/embed.html.erb` only when conversations are active: the embed side of the messages, session exchange, comment, edit and delete, and one new token request after a 401. Insert HTML with `DOMParser` and `replaceChildren` (R18), use `credentials: "omit"`, and keep token and session in memory only
- [ ] T052 [US1] Update `frontend/discourse/scripts/js/embed-application.js` so resize messages follow content changes and link and hashtag fixes also run on replaced content (depends on T051)

#### Turning a host on

- [ ] T053 [P] [US1] Create `app/services/embed_conversations/rotate_key.rb` following the key state diagram in data-model.md, setting `data-model.md` `EmbeddableHostKey.created_by_id` and `EmbeddableHostKey.expires_at` and logging generate or rotate
- [ ] T054 [P] [US1] Create `app/services/embed_conversations/update_host_settings.rb` for `data-model.md` `EmbeddableHost.commenting_enabled` and `EmbeddableHost.sign_in_url`, refusing any other field and logging the changes. Later stories add their fields here
- [ ] T055 [US1] Create `app/controllers/embedding_hosts_controller.rb` (`show`, `update`, `key`), its serializers in `app/serializers/`, and routes in `config/routes.rb` that also serve the page on a direct visit. Authorize with `can_manage_embed_host?`; send `no-store` with the key; include key status, "generate a new key" when undecryptable, and refused-token counts (depends on T053, T054)
- [ ] T056 [US1] Build the host page: `/embedding/hosts/:id` in `frontend/discourse/app/routes/app-route-map.js`, `frontend/discourse/app/routes/embedding/`, `frontend/discourse/app/templates/embedding/` and `frontend/discourse/app/components/embedding/`, with a key section (shown once, copy button, server-only warning) and a FormKit form for commenting and sign-in URL. Link to it from `frontend/discourse/admin/components/embeddable-host.gjs`. Add QUnit tests in `frontend/discourse/tests/integration/components/embedding/` (depends on T055)
- [ ] T057 [US1] Write `docs/developer-guides/docs/06-general-guides/06-embedded-conversations.md` with the token format and working Node, PHP and Python examples, stating that tokens are created on the server and the key never reaches the browser (FR-051). Run each example and check its token with `EmbedConversations::ReaderToken` (depends on T036)

**Checkpoint**: US1's independent test passes. Do not enable it for partners before US2 and US3

---

## Phase 4: User Story 2 - One identity with an existing forum account (Priority: P1)

**Goal**: A member confirms once, then comments as themselves, and **Open full discussion** takes them to the topic signed in

**Independent Test**: Create a member, present a token with their email, and check that no comment or session is possible as them until they confirm and that no second account is created

### Tests for User Story 2 ⚠️

- [ ] T058 [P] [US2] Write `spec/lib/embed_conversations/ticket_spec.rb`: lifetimes, tampering, and a confirm ticket refused as a continue ticket and the reverse
- [ ] T059 [P] [US2] Write `spec/services/embed_conversations/approve_host_spec.rb` and `remove_link_spec.rb` in the same directory: this-host and all-hosts scope, wrong account refused, suspended link restored, removal clearing the all-hosts flag on every link of that member, and an open session ending
- [ ] T060 [P] [US2] Write `spec/services/embed_conversations/send_confirmation_spec.rb` and `redeem_confirmation_spec.rb` in the same directory: 3 per account per day across hosts, one-hour expiry, concurrent use succeeding once, second factor required, and staged and inactive accounts
- [ ] T061 [P] [US2] Add cases to `spec/models/email_token_spec.rb` and `spec/requests/session_controller_spec.rb`: a full login or confirmed email token proves ownership and suspends unapproved links; impersonation does not (FR-009)
- [ ] T062 [P] [US2] Write `spec/requests/embed_accounts_controller_spec.rb` for section 2 of `contracts/http-api.md`: `X-Frame-Options: DENY` and `frame-ancestors 'none'` on every page, `GET` not using up a link, no account details when signed out, the same reply whether or not an email was sent, continue as linked, other and signed-out browser, and suspended, unapproved, read-only and second-factor cases
- [ ] T063 [P] [US2] Write `spec/requests/embed_reader_links_controller_spec.rb`: own links only; an admin can remove one but does not receive the reader id
- [ ] T064 [P] [US2] Add cases to `spec/services/user_merger_spec.rb`, `spec/services/user_anonymizer_spec.rb` and `spec/models/user_spec.rb` for data-model.md "Account lifecycle"
- [ ] T065 [P] [US2] Extend `spec/system/embed_conversations_spec.rb`: confirm by signed-in session and by emailed link with the embed updating itself, decline, and **Open full discussion** in all three browser states

### Implementation for User Story 2

- [ ] T066 [P] [US2] Create `lib/embed_conversations/ticket.rb`: encrypted confirm and continue tickets with separate purposes (R10, R11)
- [ ] T067 [US2] Extract the checks in `SessionController#email_login` to `app/controllers/concerns/email_login_checks.rb` and use it from `app/controllers/session_controller.rb`. Existing session specs must pass unchanged
- [ ] T068 [US2] Set `EmbedCreatedAccount.ownership_proven_at` and `data-model.md` `EmbedReaderLink.suspended_at` in `lib/auth/default_current_user_provider.rb` (`log_on_user`, except impersonation) and in `EmailToken.confirm` in `app/models/email_token.rb`. Ordinary accounts must cost no more than one indexed lookup
- [ ] T069 [P] [US2] Create `app/services/embed_conversations/approve_host.rb` and `app/services/embed_conversations/remove_link.rb`, writing `data-model.md` `EmbedReaderLink.approved_at` and `EmbedReaderLink.approved_for_all_hosts`
- [ ] T070 [US2] Create `app/services/embed_conversations/send_confirmation.rb` and the email in `app/mailers/user_notifications.rb`, naming the host and what approval allows. Store only a hash in Redis
- [ ] T071 [US2] Create `app/services/embed_conversations/redeem_confirmation.rb`: consume the link atomically, after the second factor passes, then call `ApproveHost` (depends on T069, T070)
- [ ] T072 [US2] Extend `app/services/embed_conversations/sign_in_reader.rb` and `app/controllers/embed_conversations_controller.rb` to return `confirm_url` and `continue_url`, treat a suspended link as needing confirmation, and link automatically when the member approved all hosts (depends on T066, T069)
- [ ] T073 [US2] Create `app/controllers/embed_accounts_controller.rb` and routes in `config/routes.rb` for section 2 of `contracts/http-api.md`, declaring the `confirm/` and `continue/` routes before `:ticket`. Send `DENY`, `no-store` and `Referrer-Policy: no-referrer`; re-check the topic before redirecting; write `data-model.md` `EmbedReaderLink.last_continued_at` (depends on T067, T066, T071)
- [ ] T074 [US2] Build the confirm and continue pages in `frontend/discourse/app/routes/embed-account/` and `frontend/discourse/app/templates/embed-account/`, with routes in `frontend/discourse/app/routes/app-route-map.js`: FR-006 wording, "this host" as the default scope, decline, second factor, switching account only by explicit choice, and refusal to render when framed. Add QUnit acceptance tests in `frontend/discourse/tests/acceptance/embed-account-test.js` (depends on T073)
- [ ] T075 [US2] Add the confirmation prompt, re-exchange on focus and every 3 seconds for up to 5 minutes, and the **Open full discussion** link to `frontend/discourse/scripts/js/embed-conversation.js` and `app/views/embed/_comment_box.html.erb` (depends on T072)
- [ ] T076 [US2] Create `app/controllers/embed_reader_links_controller.rb`, its serializer and routes (section 5 of `contracts/http-api.md`), and list the links with a remove button in `frontend/discourse/app/templates/preferences/security.gjs`. Add cases to `frontend/discourse/tests/acceptance/user-preferences-security-test.js` (depends on T069)
- [ ] T077 [P] [US2] Apply data-model.md "Account lifecycle" in `app/services/user_merger.rb`, `app/services/user_anonymizer.rb` and the associations in `app/models/user.rb`

**Checkpoint**: Holding a key and a member's email gives no access without that member's confirmation

---

## Phase 5: User Story 3 - Members-only articles keep members-only comments (Priority: P1)

**Goal**: Members read and join restricted conversations; everyone else sees a count and an invitation

**Independent Test**: Load the same restricted article as member, non-member and visitor, in every order within a minute, and compare what each receives

### Tests for User Story 3 ⚠️

- [ ] T078 [P] [US3] Write `spec/lib/embed_conversations/visitor_fragment_spec.rb`: one render under concurrent requests, previous copy served while refreshing, separate entries per topic, variant and locale, a failed render not blocking later ones, and a category becoming restricted never serving the old comments
- [ ] T079 [P] [US3] Add a matrix to `spec/requests/embed_conversations_controller_spec.rb` and `spec/requests/embed_controller_spec.rb` with the anonymous cache enabled: every order of member, non-member, visitor and forum-signed-in admin gives the right response (SC-005). Also: no title, author or topic address in the teaser, a restricted topic that is not a host's article refused as today, and access lost between load and submission
- [ ] T080 [P] [US3] Extend `spec/system/embed_conversations_spec.rb`: member sees comments and box; visitor and non-member see the teaser

### Implementation for User Story 3

- [ ] T081 [US3] Create `lib/embed_conversations/visitor_fragment.rb`: fresh for 60 seconds, kept for 5 minutes, one refresh under a Redis lock (R5). Always render with an anonymous guardian, so nothing a signed-in viewer can see is stored
- [ ] T082 [P] [US3] Create `app/views/embed/_teaser.html.erb` with the count and "Members can join this conversation", its style in `app/assets/stylesheets/embed.scss`, and pluralized strings in `config/locales/server.en.yml`
- [ ] T083 [US3] In `EmbedController#comments` in `app/controllers/embed_controller.rb`, for sign-in-active hosts, check access before choosing the `comments` or `teaser` fragment. Render a restricted article for someone signed in on the forum without the fragment and with `no-store`. Hosts without a key keep today's path (depends on T081, T082)
- [ ] T084 [US3] Return the teaser with 403 from `app/controllers/embed_conversations_controller.rb` when the reader cannot read the category, on load and on every write, and show it from `frontend/discourse/scripts/js/embed-conversation.js`, keeping any text the reader had typed (depends on T082)

**Checkpoint**: First release is complete. US1, US2 and US3 can be enabled together for beta partners

---

## Phase 6: User Story 4 - A host team sets up its own host (Priority: P2)

**Goal**: An admin names a team; the team runs its host without further admin help

**Independent Test**: As a non-staff team member, complete setup from the user menu; as a non-member, fail to see or change the same host

### Tests for User Story 4 ⚠️

- [ ] T085 [P] [US4] Add cases to `spec/models/embeddable_host_spec.rb` and `spec/models/group_spec.rb`: each ineligible group type refused, the same settings refused on a group while it is a team, and a deleted group leaving the host without a team (FR-028)
- [ ] T086 [P] [US4] Write `spec/services/embed_conversations/revoke_keys_spec.rb`, and extend `update_host_settings_spec.rb` there with category cases: a category only the individual member can create topics in is refused, and existing articles do not move (FR-034)
- [ ] T087 [P] [US4] Extend `spec/requests/embedding_hosts_controller_spec.rb` and `spec/requests/admin/embeddable_hosts_controller_spec.rb`: list contents, another team's host, a member removed between requests, `host` and `team_group_id` refused from a team, and `suggest_key_revocation`
- [ ] T088 [P] [US4] Write `spec/system/embedding_host_page_spec.rb` with a page object in `spec/system/page_objects/pages/embedding_host.rb`: full setup from the user menu by a non-staff member

### Implementation for User Story 4

- [ ] T089 [US4] Validate `data-model.md` `EmbeddableHost.team_group_id` in `app/models/embeddable_host.rb`, and block the matching settings in `app/models/group.rb` while the group is a team (R13)
- [ ] T090 [P] [US4] Create `app/services/embed_conversations/revoke_keys.rb`: delete all the host's keys, raise `EmbeddableHost.embed_session_epoch`, and log, in one transaction
- [ ] T091 [US4] Accept `team_group_id` in `app/controllers/admin/embeddable_hosts_controller.rb`, log team changes, and return `suggest_key_revocation`; add the field to `app/serializers/embeddable_host_serializer.rb` (depends on T089)
- [ ] T092 [US4] Add the team chooser and the revocation prompt after a team change to `frontend/discourse/admin/components/admin-embedding-host-form.gjs`; update `EmbeddableHost` in `frontend/discourse/admin/models/embedding.ts` and pin it in `frontend/discourse/type-tests/models/embedding-test.ts` (depends on T091)
- [ ] T093 [US4] Add `category_id` to `app/services/embed_conversations/update_host_settings.rb`, checking the *team group's* topic creation permission for team members and admins alike on the host page
- [ ] T094 [US4] Add `index`, `DELETE key` and eligible categories to `app/controllers/embedding_hosts_controller.rb`, its serializers and `config/routes.rb` (depends on T090, T093)
- [ ] T095 [US4] Add a "has embeddable hosts" attribute to `app/serializers/current_user_serializer.rb`, its field in `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts`, and the **Embedding** item in `frontend/discourse/app/components/user-menu/profile-tab-content.gjs`. No query with the feature off
- [ ] T096 [US4] Add the host list, category chooser, rotation explanation, "revoke now" confirmation, and an admin-only "no team" notice to `frontend/discourse/app/templates/embedding/` and `frontend/discourse/app/components/embedding/`, with QUnit tests in `frontend/discourse/tests/integration/components/embedding/` (depends on T094)

**Checkpoint**: A team can set up a host alone; no other host is reachable

---

## Phase 7: User Story 5 - The host team moderates its comments (Priority: P2)

**Goal**: The team handles flags, held comments and topic state on its own articles only

**Independent Test**: Flag a comment on a host's article and one on an ordinary topic in the same category; the team can see and handle only the first

### Tests for User Story 5 ⚠️

- [ ] T097 [P] [US5] Add a permission matrix to `spec/lib/guardian/topic_guardian_spec.rb`, `spec/lib/guardian/post_guardian_spec.rb` and `spec/lib/guardian/user_guardian_spec.rb`: every row of the plan's "Host team permissions" table is allowed on a host's article and refused on an ordinary topic in the same category, and **every listed exclusion** is refused (archive, split/merge, move, edit, change owner, staff notes, topic deletion, user suspension, silencing and deletion)
- [ ] T098 [P] [US5] Add cases to `spec/models/reviewable_spec.rb`, `spec/models/reviewable_queued_post_spec.rb`, `spec/requests/reviewables_controller_spec.rb` and `spec/jobs/notify_reviewable_spec.rb`: visibility, counts and notifications limited to flagged and queued posts on the team's articles, with category moderation on and off, and no email or IP address in any response (FR-038)
- [ ] T099 [P] [US5] Add cases to `spec/lib/post_destroyer_spec.rb`, `spec/lib/post_action_creator_spec.rb` and `spec/lib/new_post_manager_spec.rb`: delete, recover, hide by flag, and the category-review exemption that follows from `can_review_topic?`
- [ ] T100 [P] [US5] Add cases to `spec/lib/guardian/embed_guardian_spec.rb` and `spec/requests/topics_controller_spec.rb`: powers survive a category change and end when the member leaves, the team changes or the host is deleted, while other roles' rights remain (FR-037); each action is logged

### Implementation for User Story 5

- [ ] T101 [US5] In `lib/guardian/topic_guardian.rb`, replace the `can_close_topic?`, `can_open_topic?` and `can_pin_unpin_topic?` aliases with methods that also accept `can_moderate_embed_article?`, and add it to `can_toggle_topic_visibility?` and `can_review_topic?`. Leave the shared method and the other aliases as they are (R12)
- [ ] T102 [US5] Add the predicate to `can_delete_post?`, `can_recover_post?`, `can_see_post?`, `filter_visible_posts` and `reviewable_post_scope` in `lib/guardian/post_guardian.rb`, and to `can_moderate_this_topic?` in `lib/post_destroyer.rb`. Keep the topic's first post undeletable by the team, since topic deletion is excluded
- [ ] T103 [US5] Allow "take action" for host teams in `lib/post_action_creator.rb`, limited to hiding the comment, and offer only that option in `frontend/discourse/app/components/modal/flag.gjs`
- [ ] T104 [US5] Extend `can_see_review_queue?` in `lib/guardian/user_guardian.rb` and `Reviewable.viewable_by` in `app/models/reviewable.rb` with the topic-based clause. Join on `TopicEmbed.embeddable_host_id`, and check the query plan on a large queue (depends on T101, T102)
- [ ] T105 [US5] Notify the host team in `app/jobs/regular/notify_reviewable.rb`, contacting nobody twice (depends on T104)
- [ ] T106 [US5] Remove `raw_email` in `app/serializers/reviewable_queued_post_serializer.rb` for reviewers whose only access is as a host team, whatever the group setting says
- [ ] T107 [US5] Log approve and reject by host teams in `app/models/reviewable_queued_post.rb`, and hide, close, pin and unlist through `app/services/staff_action_logger.rb`, without duplicating entries already written for staff (FR-047)
- [ ] T108 [US5] Give close its own include condition in `app/serializers/topic_view_details_serializer.rb`, so archive, split/merge, staff notes and `can_moderate_category` stay off for host teams, and show only the allowed actions in `frontend/discourse/app/components/topic-admin-menu.gjs`. Update `spec/serializers/topic_view_details_serializer_spec.rb` and, if a field changes, `frontend/discourse/type-tests/models/topic-details-test.ts` (depends on T101)

**Checkpoint**: Teams moderate their own articles and gain nothing else

---

## Phase 8: User Story 6 - Articles are open for comments when published (Priority: P2)

**Goal**: Feed entries become topics within one interval, and failures explain themselves

**Independent Test**: Publish an entry in a test feed and see its topic within one checking interval; break the feed and see why on the host page

### Tests for User Story 6 ⚠️

- [ ] T109 [P] [US6] Write `spec/lib/embed_conversations/feed_parser_spec.rb` with fixtures in `spec/fixtures/feed/`: RSS 2.0, Atom 1.0, sitemap, sitemap index reported as unsupported, malformed XML, external entities, entity expansion, and relative and missing links
- [ ] T110 [P] [US6] Write `spec/services/embed_conversations/check_feed_spec.rb` and `spec/jobs/poll_embed_feeds_spec.rb`: size, time and redirect limits, the 100 new entry limit with the rest picked up later, overlap prevented, one host's failure not affecting others, status recorded for each kind of failure, and nothing with the feature off
- [ ] T111 [P] [US6] Write `spec/jobs/import_embed_feed_entry_spec.rb`: create, update without a duplicate, unchanged entry not fetched, link or final address belonging to another host skipped, and stop after three failures until the entry changes

### Implementation for User Story 6

- [ ] T112 [P] [US6] Create `lib/embed_conversations/feed_parser.rb` with network access and entity expansion off, returning link and fingerprint per entry (R15)
- [ ] T113 [US6] In `app/models/topic_embed.rb` and `lib/topic_retriever.rb`, fetch articles of hosts with a team under the address policy, capped at 10 MB and 20 seconds (R14), and let the caller check the final address before import. Hosts without a team keep today's behaviour
- [ ] T114 [US6] Create `app/services/embed_conversations/check_feed.rb`: fetch under the policy, parse, enqueue changed entries, and record `data-model.md` `EmbeddableHost.feed_checked_at`, `EmbeddableHost.feed_http_status`, `EmbeddableHost.feed_entry_count`, `EmbeddableHost.feed_error` and `EmbeddableHost.feed_response_excerpt`. Store no excerpt for a refused address. Update `data-model.md` `EmbeddableHostFeedEntry.last_seen_at` and purge old entries (depends on T112)
- [ ] T115 [US6] Create `app/jobs/regular/import_embed_feed_entry.rb`, writing `data-model.md` `EmbeddableHostFeedEntry.fingerprint` only after a successful import and maintaining `EmbeddableHostFeedEntry.failed_attempts` (depends on T113)
- [ ] T116 [US6] Create `app/jobs/scheduled/poll_embed_feeds.rb` (every minute, enqueues due hosts) and `app/jobs/regular/poll_embed_host_feed.rb` (low priority, one mutex per host) (depends on T114, T115)
- [ ] T117 [US6] Add `data-model.md` `EmbeddableHost.feed_url` to `app/services/embed_conversations/update_host_settings.rb`, clearing the previous feed's status and entries when it changes, and add feed status to the serializer behind `app/controllers/embedding_hosts_controller.rb`. Cover both in `spec/services/embed_conversations/update_host_settings_spec.rb` and `spec/requests/embedding_hosts_controller_spec.rb`
- [ ] T118 [US6] Add the feed field and status panel to `frontend/discourse/app/components/embedding/`, showing the excerpt only as escaped text, with a QUnit test in `frontend/discourse/tests/integration/components/embedding/` using an excerpt that contains markup (depends on T117)

**Checkpoint**: Public feeds create and update topics; a failing feed is explained on the host page

---

## Phase 9: User Story 7 - An intranet blog (Priority: P3)

**Goal**: An approved internal blog can be imported, and nothing else internal can be reached

**Independent Test**: With one approved internal address, import from it and confirm every other internal address stays unreachable

**Depends on**: US6 (feed checking and bounded article fetch)

### Tests for User Story 7 ⚠️

- [ ] T119 [P] [US7] Write `spec/integration/embed_intranet_host_spec.rb`: feed, article, article image and avatar each succeed on the approved address and fail on an unapproved one, directly and by redirect; approval removed later stops the next check; an approved address does nothing for a host not marked intranet or for link previews
- [ ] T120 [P] [US7] Extend `spec/services/embed_conversations/update_host_settings_spec.rb` and `spec/requests/embedding_hosts_controller_spec.rb`: unapproved address refused with an explanation and **no request made**, and a team cannot approve one

### Implementation for User Story 7

- [ ] T121 [US7] Add `data-model.md` `EmbeddableHost.intranet` to `app/services/embed_conversations/update_host_settings.rb`, requiring an approved address for it and for an internal `EmbeddableHost.feed_url`, decided without contacting the address
- [ ] T122 [US7] Fetch images of a team host's articles under its address policy in `app/jobs/regular/pull_hotlinked_images.rb`, resolving the host from the post's `TopicEmbed`. Other posts keep today's behaviour
- [ ] T123 [US7] Accept `http` for the embed origin and avatar address of an approved intranet host, as the contracts allow, in `app/controllers/embed_controller.rb` and `lib/embed_conversations/reader_token.rb`, and add its `http` origin to the frame ancestors in `app/models/embeddable_host.rb`
- [ ] T124 [US7] Add the **Intranet host** checkbox and the "an admin must approve this address" message in `frontend/discourse/app/components/embedding/`, and in `frontend/discourse/admin/components/admin-embedding-host-form.gjs` warn when a team is assigned to a host that relies on `allowed_internal_hosts` (depends on T121)

**Checkpoint**: Only exact, approved addresses are reachable, and only for intranet hosts

---

## Phase 10: User Story 8 - Host reporting (Priority: P3)

**Goal**: A desk sees activity and downloads a list it can match with its subscribers

**Independent Test**: Post comments from several readers, then compare the host page and the downloaded list with the known activity

### Tests for User Story 8 ⚠️

- [ ] T125 [P] [US8] Write `spec/queries/embed_conversations/host_report_spec.rb`: 30-day boundary, forum-written comments counted, first posts, hidden, deleted and other hosts' comments excluded, and the continued percentage with no sign-ins
- [ ] T126 [P] [US8] Write `spec/lib/embed_conversations/spreadsheet_safe_spec.rb`, and extend `spec/requests/embedding_hosts_controller_spec.rb`: six columns in order, no email or IP address, blank reader id for commenters without a link to this host, 366-day limit, invalid dates, download logged, and refusal after leaving the team

### Implementation for User Story 8

- [ ] T127 [P] [US8] Create `app/queries/embed_conversations/host_report.rb` over `posts` joined to `topic_embeds` (R16), returning the FR-044 figures from `EmbedReaderLink.last_signed_in_at` and `EmbedReaderLink.last_continued_at`, and the commenter rows
- [ ] T128 [P] [US8] Create `lib/embed_conversations/spreadsheet_safe.rb`, prefixing the cells named in R16
- [ ] T129 [US8] Add `report` and `commenters.csv` to `app/controllers/embedding_hosts_controller.rb` and `config/routes.rb` per `contracts/http-api.md`, with `no-store`, a rate limit and a log entry for each download (depends on T127, T128)
- [ ] T130 [US8] Add the report and the period picker with download to `frontend/discourse/app/components/embedding/`, using ui-kit table and date controls, with a QUnit test in `frontend/discourse/tests/integration/components/embedding/` (depends on T129)

**Checkpoint**: All stories work independently

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Rollout, proof of the shared guarantees, and handoff

- [ ] T131 [P] Create `app/services/problem_check/embed_host_teams.rb`, register it in `app/models/problem_check.rb`, and test it in `spec/services/problem_check/embed_host_teams_spec.rb`: shown when the feature is on and a host has no team, linking to the team setting (FR-050, R19)
- [ ] T132 [P] Complete `docs/developer-guides/docs/06-general-guides/06-embedded-conversations.md`: embed options and messages, host teams, rotation and revocation, feeds, intranet approval including the global setting, and that readers on DiscourseConnect forums sign in on the forum first (R9)
- [ ] T133 Write `spec/integration/embed_conversations_disabled_spec.rb`: with the feature off, and separately for a host with no team, key or commenting, embeds, moderation rights, review queue and imports match today's behaviour, every new address returns 404, and turning it off ends open sessions (FR-049)
- [ ] T134 Write `spec/integration/embed_conversations_secrets_spec.rb`: run sign-in, confirmation, key and feed flows and check that keys, tokens, sessions and emailed link values appear in no log, staff action entry, job argument that outlives its run, or serialized response (FR-017, FR-031)
- [ ] T135 Update schema annotations in `app/models/` for the changed and new models, and confirm `db/structure.sql` matches a clean migration with `bin/rake db:check_structure_dump`
- [ ] T136 Check the comment box, teaser, account pages and host page by keyboard and screen reader, on mobile widths, in dark mode and in a right-to-left locale; fix issues in `app/assets/stylesheets/embed.scss` and `frontend/discourse/app/components/embedding/`
- [ ] T137 Run the load check in `specs/001-embedded-conversations/quickstart.md` for an open and a restricted article, and fix `lib/embed_conversations/visitor_fragment.rb` or `app/controllers/embed_controller.rb` if SC-004 is missed
- [ ] T138 Run `bin/lint --fix` on all changed files, `pnpm lint:types`, and the automated checks in `specs/001-embedded-conversations/quickstart.md`
- [ ] T139 Run quickstart scenarios 1 to 13 in `specs/001-embedded-conversations/quickstart.md`, including Safari and Firefox with third-party cookies blocked, and report any that could not be run

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─> Foundational ─┬─> US1 ─┬─> US2 ──┐
                       │        ├─> US3 ──┴─> first release (enable together)
                       │        └─> US4 ─┬─> US6 ─> US7
                       │                 └─> US8 (also needs US2)
                       └─> US5
All chosen stories ─> Polish
```

- **US1**: needs only Foundational
- **US2 and US3**: extend US1's session and conversation endpoints; independent of each other
- **US4**: extends the host page and settings service that US1 creates for admins
- **US5**: needs only Foundational, because a team can be assigned in tests or the console; in practice it ships after US4
- **US6**: adds its fields to the US4 host page; checking and import need only Foundational
- **US7**: needs US6
- **US8**: needs US1's recorded comments and links, US2's `last_continued_at`, and the US4 host page

### Within each story

Tests, then models and libraries, then services, then endpoints, then interface. An explicit "(depends on …)" is the minimum. Tasks without `[P]` share a file with, or build on, a neighbouring task.

### Parallel opportunities

- **Foundational**: the four spec tasks together after the migrations; then T012, T013 and T014; the address policy group (T020 to T022) alongside article assignment (T015 to T019)
- **Between stories**: US2 and US3 after US1, and US5 at any time after Foundational. US2 and US3 both edit `embed-conversation.js` and `embed_conversations_controller.rb`, so merge those tasks in turn
- **Within stories**: all test tasks of a story, except where two extend the same spec file as another story in progress

---

## Parallel Examples

```text
US1  T036 reader_token.rb | T037 session.rb | T038 embed_reader_guardian.rb | T053 rotate_key.rb | T054 update_host_settings.rb
US2  T066 ticket.rb | T069 approve_host.rb, remove_link.rb | T077 merge and anonymize
US3  T078 fragment spec | T079 access matrix | T082 _teaser.html.erb
US4  T085 model specs | T086 service specs | T090 revoke_keys.rb
US5  T097 guardian matrix | T098 review queue specs | T099 post specs
US6  T109 parser spec | T110 check spec | T111 import spec
US7  T119 integration spec | T120 settings specs
US8  T127 host_report.rb | T128 spreadsheet_safe.rb
```

---

## Implementation Strategy

### MVP

1. Setup and Foundational
2. US1, then stop and run its independent test internally
3. US2 and US3
4. Enable the setting for beta partners. The smallest demo is US1; the smallest **safe release** is US1, US2 and US3

### Incremental delivery

Each later step can be deployed with the setting off or on:

1. US4 and US5: teams take over from admins and moderators
2. US6, then US7: feeds, then intranet hosts
3. US8 and Polish: reporting, admin notice and full documentation

---

## Decisions made while generating these tasks

Nobody was available to answer questions, so these were decided here:

- **Tests are included**, for the reason given at the top.
- **The host page is first built in US1** for admins, and US4 opens it to teams. The plan says admins generate keys in the first release; this avoids a temporary admin screen.
- **All tables are created in Foundational**, as in the plan's phase 0, although feed entries are first used in US6.
- **The teaser and visitor fragment apply only to hosts with a usable key**, because FR-049 keeps other hosts as they are today.
- **The visitor fragment is always rendered anonymously.** The plan does not say this, but `/embed/comments` can receive forum cookies, so rendering as the current user could store private content.
- **Files the plan does not list** are needed: `topic_view_details_serializer.rb` and `reviewable_queued_post_serializer.rb` (US5), `topic_retriever.rb` (US6), and `app/queries/embed_conversations/host_report.rb` (US8).

## Notes

- D1 to D4 in the spec still need confirmation from Sofia Lindqvist and Arjun Mehta before implementation starts (plan, Before Implementation). SC-001's denominator must be fixed before beta.
- SC-001 and SC-010 are measured after release, so no task covers them.
- Commit after each task or logical group, and stop at any checkpoint to validate.
