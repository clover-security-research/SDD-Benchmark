# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md (D1–D19), data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md enumerates the RSpec and QUnit files to create, and the quickstart lists the test commands. Test tasks sit in each story's phase and are not a test-first gate unless a task says so.

**Organization**: Tasks are grouped by user story (spec.md priorities: US1–US4 are P1, US5–US6 are P2, US7 is P3). Reader sign-in (FR-001–FR-007) is blocking for every reader-facing story, so it is in Phase 2.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US7, only in user story phases
- Field constraints cite `data-model.md` as `` `data-model.md` `table.field` ``; the constraint itself is not repeated here

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, settings and audit types that later phases reference

- [X] T001 Promote `jwt` 3.3.1 to a direct entry in `Gemfile`, keeping the locked version in `Gemfile.lock` unchanged (plan.md Technical Context, research.md D2)
- [X] T002 [P] Add the five settings to `config/site_settings.yml` in area `embedding`: `embed_conversations_enabled`, `embed_reader_token_max_age_hours`, `embed_feed_poll_minutes`, `embed_comment_box_min_trust_level`, `embed_intranet_hosts_enabled`. Defaults and ranges: research.md D15 and `data-model.md` "Validation rules from requirements". Add descriptions to `config/locales/server.en.yml`. Follow `.skills/discourse-site-settings`
- [X] T003 [P] Add `embeddable_host_team_change`, `embeddable_host_key_generate`, `embeddable_host_key_rotate`, `embeddable_host_settings_change` and `embed_commenter_export` to `UserHistory.actions` in `app/models/user_history.rb`, with labels in `config/locales/server.en.yml` (FR-036, FR-041)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, token verification, reader sessions and identity linking. Every reader-facing story needs these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create migration `db/migrate/<timestamp>_add_conversation_fields_to_embeddable_hosts.rb` adding these columns, each per `data-model.md` `embeddable_hosts.<field>`: `team_group_id` (FK to groups, ON DELETE SET NULL), `comments_enabled`, `signin_url`, `signin_key_ciphertext`, `previous_signin_key_ciphertext`, `previous_signin_key_expires_at`, `feed_url`, `feed_next_check_at`, `feed_last_checked_at`, `feed_last_status`, `feed_last_entry_count`, `feed_last_excerpt`, `feed_last_error`, `intranet`. Add the partial index on `feed_next_check_at` (WHERE feed_url IS NOT NULL) and the index on `team_group_id`. Follow `.skills/discourse-migration`
- [X] T005 [P] Create migration `db/migrate/<timestamp>_create_embed_reader_links.rb` for table `embed_reader_links`, per `data-model.md` `embed_reader_links.reader_subject`, `embed_reader_links.last_avatar_url`, `embed_reader_links.last_seen_at`, `embed_reader_links.user_id` and `embed_reader_links.embeddable_host_id` (cascade FKs). Add the unique index on (embeddable_host_id, reader_subject) and the index on user_id. Follow `.skills/discourse-migration`
- [X] T006 [P] Create migration `db/migrate/<timestamp>_create_embeddable_host_moderation_grants.rb` for table `embeddable_host_moderation_grants`, per `data-model.md` `embeddable_host_moderation_grants.embeddable_host_id` and `embeddable_host_moderation_grants.category_moderation_group_id` (cascade FKs). Add the unique index on the pair and the index on category_moderation_group_id. Follow `.skills/discourse-migration`
- [X] T007 Regenerate `db/structure.sql` after T004–T006 and confirm the diff holds only these three tables and their indexes and foreign keys
- [X] T008 Update `app/models/embeddable_host.rb`: `belongs_to :team_group` (optional), `has_many` for reader links and moderation grants, and validations for `feed_url` (`data-model.md` `embeddable_hosts.feed_url`), `signin_url` (`data-model.md` `embeddable_hosts.signin_url`), `intranet` (`data-model.md` `embeddable_hosts.intranet`) and `feed_last_excerpt` (`data-model.md` `embeddable_hosts.feed_last_excerpt`)
- [X] T009 Add encrypted sign-in key accessors to `app/models/embeddable_host.rb` using `ActiveSupport::MessageEncryptor` keyed from `Rails.application.secret_key_base` (research.md D3). Ciphertext lives in `embeddable_hosts.signin_key_ciphertext` and `embeddable_hosts.previous_signin_key_ciphertext` (`data-model.md`). Ciphertext and key values must not appear in `as_json` output (FR-041). Sequential after T008
- [X] T010 [P] Create `app/models/embed_reader_link.rb` (belongs_to embeddable host and user). After creation only `last_avatar_url` and `last_seen_at` change; `reader_subject` never changes (`data-model.md` `embed_reader_links.reader_subject`, FR-004)
- [X] T011 [P] Create `app/models/embeddable_host_moderation_grant.rb` (belongs_to embeddable host and category moderation group), per `data-model.md` `embeddable_host_moderation_grants`
- [X] T012 Create `app/controllers/concerns/embed_conversations_gate.rb`: a before_action that returns 404 when `SiteSetting.embed_conversations_enabled` is off. Every new embed and host-page controller includes it (FR-037, SC-010)
- [X] T013 [P] Create `lib/embed_conversations/reader_token.rb`: verify the HS256 JWT with `JWT.decode(..., algorithms: ["HS256"])`. Try the current key first, and the previous key only while `embeddable_hosts.previous_signin_key_expires_at` is in the future. Apply the checks in the order in `contracts/reader-token.md` "Acceptance": host match (case-insensitive), `iat` not in the future, `exp` in the future, `exp - iat` within `embed_reader_token_max_age_hours` (`data-model.md` "Validation rules from requirements"), `sub` 1–255 characters, `email` present, `avatar_url` https if present. Raise one error class with no detail (FR-001, FR-002)
- [X] T014 [P] Create `spec/lib/embed_conversations/reader_token_spec.rb` covering each refusal rule in `contracts/reader-token.md`, `alg: none`, and the previous-key window
- [X] T015 [P] Create `lib/embed_conversations/reader_session_store.rb` over `Discourse.redis`. Key `embed-reader-session:<session_id>`, TTL = token_exp − now. Value holds `embeddable_host_id`, `user_id` and `token_exp`. Lookup refuses after `token_exp` or when the host differs (`data-model.md` "Embed reader session", research.md D4)
- [X] T016 Create `app/services/embed_conversations/link_reader.rb` (Service::Base). Match order: existing link for (host, reader subject); then existing user with the token's email (case-insensitive); otherwise create a user with the token's name, a `UserNameSuggester` username, a confirmed email and no password. Insert the link with `INSERT ... ON CONFLICT DO NOTHING`, then re-read (research.md D8, D18). Cite `data-model.md` `embed_reader_links.reader_subject`. Sequential after T010
- [X] T017 Create `app/services/embed_conversations/create_reader_session.rb` (Service::Base). Verify the token via T013, check the host matches the embedded host, link via T016, store via T015, and return the session id, `expires_at` and user summary. Never set cookies and never call `log_on_user` (FR-007)
- [X] T018 Create `app/controllers/embed_reader_sessions_controller.rb`: POST `/embed/reader-session` takes `reader_token` and `embed_url` and returns 201, 401 `invalid_reader_token` or 404. DELETE returns 204. Include the T012 gate. Add both routes in the existing `embed/` scope in `config/routes.rb`. Skip form CSRF, as the embed controller already does; the session header is the credential (plan.md Constitution Check)
- [X] T019 [P] Create `spec/requests/embed_reader_sessions_controller_spec.rb`: a valid token returns 201 with no `Set-Cookie`; each refusal in `contracts/reader-token.md` returns the same 401 body; the flag off returns 404; `GET /session/current.json` still reports no user after session creation (FR-007)

**Checkpoint**: Schema, token verification, linking and reader sessions work. User stories can begin.

---

## Phase 3: User Story 1 - Signed-in host readers comment under an article (Priority: P1) 🎯 MVP

**Goal**: A signed-in host reader posts a comment in the embed under their forum account, with no new tab and no cookie prompt. Signed-out visitors see a "Sign in to comment" button.

**Independent Test**: With commenting on for a host, sign in as a host reader, open an article, post a comment, and confirm it appears at once under that reader's forum account. Open the same article signed out and confirm the comment box is replaced by "Sign in to comment".

### Tests for User Story 1

- [X] T020 [P] [US1] Create `spec/services/embed_conversations/create_comment_spec.rb`: each refusal reason (`commenting_off`, `trust_level`, `not_visible`, `closed`, `suspended`, `silenced`, deleted or hidden topic) returns that reason and creates no post. A reader without create permission in a category they can read can comment (FR-010). Rate-limit and length errors pass through unchanged (FR-009)
- [X] T021 [P] [US1] Create `spec/requests/embed_comments_controller_spec.rb` covering the status codes in `contracts/embed-api.md` for POST, PUT and DELETE. Another user's post returns 403. A repeated `Idempotency-Key` returns the same post

### Implementation for User Story 1

- [X] T022 [US1] Create `app/services/embed_conversations/create_comment.rb` (Service::Base). Check order: flag, `comments_enabled`, `embed_comment_box_min_trust_level` (FR-039), `guardian.can_see?(topic)` for the linked user, closed, deleted or hidden topic. Then call `PostCreator.create(user, raw:, topic_id:, skip_guardian: true)` (research.md D7). Map failures to the reasons in `contracts/embed-api.md`. Honour an optional `Idempotency-Key` through `embed-comment-idem:<user_id>:<key>`, 60 seconds, value is the post id (D18). Confirm whether `skip_guardian` keeps slow-mode and rate checks; if not, add them here (research.md open item 1)
- [X] T023 [P] [US1] Create `app/services/embed_conversations/update_comment.rb`: edits only the session user's own post, within the forum's edit window via `Guardian#can_edit_post?`. Otherwise 403 (FR-012)
- [X] T024 [P] [US1] Create `app/services/embed_conversations/delete_comment.rb`: deletes only the session user's own post, within the forum's delete window via `Guardian#can_delete_post?` (FR-012)
- [X] T025 [US1] Create `app/controllers/embed_comments_controller.rb`. POST returns 201 with `post` (id, post_number, username, cooked, created_at, can_edit, can_delete) or 401, 403, 422, 429. PUT `/embed/comments/:post_id` returns 200. DELETE returns 204. Requires the `X-Embed-Reader-Session` header, not cookies. Include the T012 gate. Add routes in `config/routes.rb`
- [X] T026 [US1] Create `public/javascripts/embed-conversations.js` (plain ES2019 JavaScript, no Ember; research.md D16). It receives `discourse-embed:reader-token` from the parent, calls `POST /embed/reader-session`, and keeps the session id in memory. It shows the comment box naming the forum username (FR-008), posts and appends the returned `post` (FR-011), and edits and deletes the reader's own posts (FR-012). It shows "Sign in to comment" when there is no session (FR-006), keeps the draft on 401, 403 and 422 (Story 1 AC7), and shows a trust-level note below `embed_comment_box_min_trust_level` (FR-039). Use `textContent` only
- [X] T027 [US1] Update `app/views/embed/comments.html.erb`: root element carries `data-comment-box` and `data-trust-required` (`contracts/embed-api.md`) and the sign-in address. Load `embed-conversations.js` only when `SiteSetting.embed_conversations_enabled` is on (research.md D16)
- [X] T028 [US1] Update `app/controllers/embed_controller.rb` `comments` action: set the comment-box data attributes, resolving the session header through `reader_session_store`. Visibility rules come later in US5. Sequential after T027
- [X] T029 [US1] Update `public/javascripts/embed.js`: send `discourse-embed:ready` after the iframe loads; expose the `onSignInRequested` option and handle `discourse-embed:sign-in-requested` by calling it with `{ signin_url }`, or navigating when the option is absent; post `discourse-embed:reader-token` and `discourse-embed:signed-out` into the iframe; accept messages only from origins matching `EmbeddableHost.url_allowed?` (`contracts/embed-messages.md`, research.md D5)
- [X] T030 [P] [US1] Add the comment-box and "Sign in to comment" strings to `config/locales/client.en.yml`, in sentence case, with placeholders for the username
- [X] T031 [US1] Create `spec/system/embed_conversations_spec.rb` (US1 flows): a signed-in host reader posts and sees the comment at once; a signed-out visitor sees "Sign in to comment" and no box; commenting off shows no box; an expired token keeps the draft. Sequential after T026–T029

**Checkpoint**: US1 works end to end on its own. Independently testable.

---

## Phase 4: User Story 2 - One identity across the embed and the forum (Priority: P1)

**Goal**: Each reader keeps one forum account across visits and host display-name changes. Avatars follow the host. "Open full discussion" opens the forum already signed in as that account.

**Independent Test**: Create a forum account with email X. Sign in on the host as a reader with email X and comment. Confirm the comment belongs to the existing account. Then use "Open full discussion" and confirm the forum opens signed in as that account.

### Tests for User Story 2

- [X] T032 [P] [US2] Create `spec/services/embed_conversations/link_reader_spec.rb`: case-insensitive email match to an existing account; new account has the suggested username and a confirmed email; a changed email on the host keeps the same account (FR-004); a repeated first request reuses the link
- [X] T033 [P] [US2] Create `spec/services/embed_conversations/sync_reader_avatar_spec.rb`: avatar fetched on creation and on change; a redirect to a disallowed address is refused; a failed fetch leaves `last_avatar_url` unchanged
- [X] T034 [P] [US2] Create `spec/services/embed_conversations/continue_to_forum_spec.rb` and `spec/requests/embed_continue_controller_spec.rb`: the nonce is single use; an expired nonce is refused; a suspended linked account gets the forum's own message and no login (FR-015)

### Implementation for User Story 2

- [X] T035 [US2] Create `app/services/embed_conversations/sync_reader_avatar.rb`: fetch `avatar_url` through `FinalDestination`, validating each hop with `FinalDestination.new(url).validate_uri`. Store through the existing avatar path. Update `embed_reader_links.last_avatar_url` only on success (FR-005, CLAUDE.md SSRF rules)
- [X] T036 [US2] Wire `EmbedConversations::SyncReaderAvatar` into `app/services/embed_conversations/link_reader.rb`: call it on account creation and whenever the token's avatar differs from `embed_reader_links.last_avatar_url` (FR-005). Sequential after T035
- [X] T037 [US2] Create `app/services/embed_conversations/continue_to_forum.rb`: create a nonce `embed-continue:<nonce>` (60 seconds; holds `user_id`, `topic_id`, `embeddable_host_id`) from the embed session. On first consumption, delete it, run the forum's suspension, silence and active checks, then `log_on_user` for the linked account. On refusal, show the forum's own message (FR-014, FR-015, research.md D9)
- [X] T038 [US2] Record the two continue endpoints in `contracts/embed-api.md`: `POST /embed/continue` (201, returns `url`) and `GET /embed/continue?nonce=` (top-level, redirects to the topic). Research D9 relies on them, but the contract does not define them yet
- [X] T039 [US2] Create `app/controllers/embed_continue_controller.rb` implementing the two endpoints in T038. Include the T012 gate. Add routes in `config/routes.rb`. Sequential after T037 and T038
- [X] T040 [US2] Update `public/javascripts/embed-conversations.js`: "Open full discussion" calls `POST /embed/continue` and opens the returned URL in a new tab (FR-014). Sequential after T026

**Checkpoint**: Identity and continue flows work. The reader stays on one account across visits.

---

## Phase 5: User Story 3 - A host team runs its own host (Priority: P1)

**Goal**: An admin names a team group for a host. Team members, without admin help, manage the host page: sign-in key, commenting, sign-in address, category, and feed status.

**Independent Test**: As an admin, create a host and name a group as its team. As a non-admin member of that group, open the host page from the user menu and change each setting. Confirm a non-member cannot open the host page.

### Tests for User Story 3

- [X] T041 [P] [US3] Create `spec/lib/guardian/embeddable_host_guardian_spec.rb`: admin, team member, non-member, host with no team (admin only), and a team that was removed
- [X] T042 [P] [US3] Create `spec/services/embeddable_hosts/sync_moderation_rights_spec.rb`: the team gains rights when named and loses them when removed, when the host is deleted, and when the category changes. Rights are kept when another host shares the category and team. Manually configured moderators are untouched (FR-023)
- [X] T043 [P] [US3] Create `spec/services/embeddable_hosts/rotate_signin_key_spec.rb`: the first generate succeeds and a second generate is refused; the previous key stays valid for 1 hour and is refused after; no key value appears in `UserHistory` (FR-021, FR-041)
- [X] T044 [P] [US3] Create `spec/requests/embeddable_hosts_controller_spec.rb` (US3 part): a non-member gets 404; a member can update the allowed fields; `team_group_id` is rejected; a category the member cannot create topics in returns 422; the key is returned once on generate (201) and never by GET; rotate returns 200 (`contracts/host-api.md`)
- [X] T045 [P] [US3] Extend `spec/requests/admin/embeddable_hosts_controller_spec.rb`: team set, changed and blanked; `embeddable_host_team_change` entries record old and new group names; create returns 201
- [X] T046 [P] [US3] Extend `spec/models/embeddable_host_spec.rb`: field validations, the encrypted key round trip, and that ciphertext is absent from serialised output

### Implementation for User Story 3

- [X] T047 [P] [US3] Create `lib/guardian/embeddable_host_guardian.rb` with `can_manage_embeddable_host?(host)`: true for admins and for members of `host.team_group_id`. Include it in `lib/guardian.rb` (FR-020, research.md D10)
- [X] T048 [US3] Create `app/services/embeddable_hosts/sync_moderation_rights.rb`: when a host has a team and a category, ensure one `CategoryModerationGroup(category_id, team_group_id)` and one grant row. On team or category change, or destroy, remove this host's grant. Delete the category group only when no other grant references it and a host created it. Never delete manually configured rows (FR-023, research.md D11)
- [X] T049 [US3] Hook `EmbeddableHosts::SyncModerationRights` into `after_save` and `after_destroy` in `app/models/embeddable_host.rb` (FR-023). Sequential after T008 and T048
- [X] T050 [US3] Create `app/services/embeddable_hosts/rotate_signin_key.rb`: generate with `SecureRandom.hex(32)` when no key exists; otherwise move the current key to `embeddable_hosts.previous_signin_key_ciphertext` and set `embeddable_hosts.previous_signin_key_expires_at` to now + 1 hour. Return the new key once. Write `embeddable_host_key_generate` or `embeddable_host_key_rotate` to `UserHistory` without key values (FR-021, FR-041, research.md D3)
- [X] T051 [US3] Create `app/controllers/embeddable_hosts_controller.rb`: `index` (GET `/embeddable-hosts`), `show` (GET `/embeddable-hosts/:id`) and `update` (PUT). `update` accepts only team-manageable fields and writes `embeddable_host_settings_change` with changed field names only. `category_id` must be a category the user can create topics in. Unauthorised or unknown hosts get 404 via `can_manage_embeddable_host?`. Include the T012 gate. Add routes in `config/routes.rb`
- [X] T052 [US3] Add `generate_signin_key` (POST `/embeddable-hosts/:id/signin-key`, 201, 409 when a key exists) and `rotate_signin_key` (POST `.../signin-key/rotate`, 200) to `app/controllers/embeddable_hosts_controller.rb`. Sequential after T051
- [X] T053 [US3] Update `app/serializers/embeddable_host_serializer.rb` (or add a host-page serializer beside it) to an allowlist. `signin_key` shows only `present`, `rotated_at` and `previous_valid_until`. Ciphertext and key values are never serialised (FR-021, FR-034, FR-041)
- [X] T054 [US3] Update `app/controllers/admin/embeddable_hosts_controller.rb`: accept `embeddable_host[team_group_id]` (blank removes the team). Changing the team or category runs the sync from T049. Write `embeddable_host_team_change` with old and new group names. Create returns 201 (CLAUDE.md)
- [X] T055 [US3] Add a team picker to the admin embedding page: `frontend/discourse/admin/controllers/admin-embedding.js` and its template, using the existing group chooser (FR-019)
- [X] T056 [P] [US3] Create the Ember routes `frontend/discourse/app/routes/embeddable-hosts/index.js` and `frontend/discourse/app/routes/embeddable-hosts/host.js` (`:id`), and their route templates (research.md D17)
- [X] T057 [US3] Register the **Embedding** user-menu entry for users who manage at least one host in `frontend/discourse/app/components/user-menu/`. Choose the registration point (research.md D17 open item 6) and record the choice in research.md D17
- [X] T058 [P] [US3] Create `frontend/discourse/app/components/embeddable-hosts/host-page.gjs`: DPageHeader and ui-kit `d-*` primitives, with settings, key and stats sections (FR-021)
- [X] T059 [P] [US3] Create `frontend/discourse/app/components/embeddable-hosts/settings-form.gjs` using FormKit: `comments_enabled`, `signin_url`, `feed_url`, and `category_id` limited to allowed categories (FR-021). Intranet is added in US6
- [X] T060 [P] [US3] Create `frontend/discourse/app/components/embeddable-hosts/signin-key-dialog.gjs`: a `d-modal` that shows the key once. The key is not stored in the WarpDrive store (FR-021)
- [X] T061 [US3] Add `frontend/discourse/tests/integration/components/embeddable-hosts/host-page-test.gjs`, `settings-form-test.gjs` and `signin-key-dialog-test.gjs`, plus `frontend/discourse/tests/acceptance/embeddable-hosts-test.js`. Cover: a member sees Embedding and the host, a non-member gets not-found, and changes persist
- [X] T062 [P] [US3] Add host-page strings to `config/locales/client.en.yml`, in sentence case

**Checkpoint**: Team self-service works without admin involvement after the admin names a team.

---

## Phase 6: User Story 4 - The host team moderates its comments (Priority: P1)

**Goal**: Team members use the usual moderation tools on topics in their host's category. Their actions are logged like any category moderator's. Other teams cannot see or act on them.

**Independent Test**: A named team member flags a comment under a host article. The flag appears in that team's review queue. The member hides the comment and closes the topic. An unrelated team member cannot see or act on it.

- [X] T063 [P] [US4] Create `spec/system/embed_conversations_moderation_spec.rb`: a reader flag under a host article appears in the team's review queue only; a team member hides the comment and it is logged in the staff action log; a closed topic refuses a reader comment with `closed`; an unrelated team cannot see or act (quickstart section 7)
- [X] T064 [P] [US4] Create `spec/services/embeddable_hosts/moderation_scope_spec.rb`: a team member who is not staff can use the moderation tools (hide, delete, close, pin, unlist, flags, post admin menu) on topics in the host's category and on none elsewhere (Story 4 AC4). A category moderator's actions are recorded in the staff action log (FR-025)
- [X] T065 [US4] Verify, through the specs in T063 and T064, that the existing `CategoryModerationGroup` path routes flags to the category's review queue and enforces the category-only scope (FR-024). Fix only what a failing spec shows, in the moderation code path it touches, and record the result in the task notes. Sequential after T063 and T064
- [X] T066 [US4] Verify that moderation actions taken by team members are written through the existing `StaffActionLogger` (FR-025). Add logging only where the spec in T064 shows a gap. Sequential after T065

**Checkpoint**: Moderation works for host teams through existing tooling, scoped to the host's category.

---

## Phase 7: User Story 5 - Members-only articles keep members-only comments (Priority: P2)

**Goal**: Comments on a restricted topic are shown only to readers who can read its category. Others see the count and the teaser. Responses are never shared through caches.

**Independent Test**: Put an article's topic in a category readable only by group G. A member of G sees comments and can comment. A visitor and a host reader outside G see only the count and the teaser. Add the outside reader to G and confirm they see the comments on the next load.

- [X] T067 [P] [US5] Create or extend `spec/requests/embed_controller_spec.rb`: a restricted topic gives an outsider the count and teaser "Members can join this conversation", with no comment text, usernames, avatars or boxes (FR-016). Membership changes apply on the next load (FR-017). Requests with a session header return `Cache-Control: private, no-store` and skip the anonymous cache (FR-018, research.md D6)
- [X] T068 [US5] Update `app/controllers/embed_controller.rb` `comments` action: compute visibility per request with `guardian.can_see?(topic)` for the session user, or anonymous. Restricted topics return count and teaser only (FR-016, FR-017). Sequential after T028
- [X] T069 [US5] Update `app/controllers/embed_controller.rb` caching: when `X-Embed-Reader-Session` is present, do not call `discourse_expires_in` and set `Cache-Control: private, no-store` (research.md D6, FR-018). Sequential after T068
- [X] T070 [US5] Update `app/views/embed/comments.html.erb` with a teaser branch that shows the count and teaser and no comment markup (FR-016). Sequential after T027
- [X] T071 [P] [US5] Add the teaser string "Members can join this conversation" to `config/locales/server.en.yml` (or the client file, following how the embed page translates)
- [X] T072 [US5] Extend `spec/system/embed_conversations_spec.rb` with the members-only flow: a member sees and posts comments; a visitor and an outsider see the teaser only; a page a member loaded is never served to a visitor (SC-006); a signed-in outsider's comment is refused (edge case). Sequential after T031

**Checkpoint**: Restricted comments stay restricted across caches and across membership changes.

---

## Phase 8: User Story 6 - New articles appear on the forum automatically (Priority: P2)

**Goal**: A host's feed is checked every `embed_feed_poll_minutes`. New articles on the host's domain become topics. Changed articles update their first post. The host page shows the last check.

**Independent Test**: Set a feed on a host, publish a new entry with a link on that host, and confirm a topic appears within 15 minutes. Break the feed and confirm the host page shows the failure time, HTTP status and the start of the response.

### Tests for User Story 6

- [ ] T073 [P] [US6] Create `spec/lib/embed_conversations/feed_fetcher_spec.rb`: the 5 MB cap stops reading; a redirect to a disallowed address is refused; an intranet host reaches a private address only when `embed_intranet_hosts_enabled` is on (FR-029, FR-031)
- [X] T074 [P] [US6] Create `spec/lib/embed_conversations/feed_parser_spec.rb`: RSS 2.0, Atom 1.0 and sitemap with `lastmod`, plus unparseable input recorded as an error
- [X] T075 [P] [US6] Create `spec/services/embeddable_hosts/poll_feed_spec.rb`: a new entry creates a topic; an off-domain link is skipped (FR-027); a changed title or body updates the first post (FR-028); 100 new entries is the cap; a failure is recorded and retried at the next check; an entry with no date is handled as new
- [X] T076 [P] [US6] Create `spec/jobs/scheduled/poll_embeddable_host_feeds_spec.rb` and `spec/jobs/regular/poll_embeddable_host_feed_spec.rb`: the flag off enqueues nothing (SC-010); due hosts are enqueued; the per-host lock prevents overlap; the next check time is set
- [X] T077 [P] [US6] Create `frontend/discourse/tests/integration/components/embeddable-hosts/feed-status-test.gjs`

### Implementation for User Story 6

- [ ] T078 [P] [US6] Create `lib/embed_conversations/feed_fetcher.rb`: fetch through `FinalDestination` with `validate_uri` on each hop. Read at most 5 MB (FR-029). Return status, body excerpt (`data-model.md` `embeddable_hosts.feed_last_excerpt`) and error. For `embeddable_hosts.intranet` hosts with the setting on, allow the private address for that host only through `FinalDestination.with_url_policy` (research.md D13). Verify that method exists before use; if not, use the nearest existing option and record it
- [X] T079 [P] [US6] Create `lib/embed_conversations/feed_parser.rb`: RSS 2.0 and Atom 1.0 through the bundled `rss` gem and `lib/feed_item_accessor.rb`; sitemap XML through Nokogiri (`<url><loc>`, `<lastmod>`). Returns entries (link, title, body, date) or an error
- [X] T080 [US6] Create `app/services/embeddable_hosts/poll_feed.rb`: fetch, parse, then skip entries whose link fails `EmbeddableHost.url_allowed?` (FR-027) and links that already have a `TopicEmbed`. Create at most 100 new entries per check (FR-029). Import each with `TopicEmbed.import` (`app/models/topic_embed.rb`), which updates the first post on change (FR-028). Record `feed_last_checked_at`, `feed_last_status`, `feed_last_entry_count`, `feed_last_excerpt` and `feed_last_error` (FR-030). Report the limit when a check stops early (FR-029)
- [X] T081 [US6] Create `app/jobs/scheduled/poll_embeddable_host_feeds.rb` (`every 1.minute`). Return at once when `embed_conversations_enabled` is off (SC-010). Otherwise enqueue `Jobs::PollEmbeddableHostFeed` for hosts with a `feed_url` and `feed_next_check_at` in the past, using the index from T004
- [X] T082 [US6] Create `app/jobs/regular/poll_embeddable_host_feed.rb`: take the per-host lock `embed-feed-lock:<host_id>` (10-minute TTL, released when done), run `EmbeddableHosts::PollFeed`, and set `feed_next_check_at` to now + `embed_feed_poll_minutes` on success or failure (`data-model.md` "Feed check" transitions, research.md D12)
- [X] T083 [US6] Update `app/controllers/embeddable_hosts_controller.rb` `update`: reset `feed_next_check_at` to now when `feed_url` changes; return 422 `intranet_hosts_disabled` when `intranet` is set to true and `embed_intranet_hosts_enabled` is off (FR-026, `contracts/host-api.md`). Sequential after T052
- [X] T084 [US6] Expose `intranet_available` in the host page payload from `app/serializers/embeddable_host_serializer.rb`. Sequential after T053
- [X] T085 [US6] Update `frontend/discourse/app/components/embeddable-hosts/settings-form.gjs` to add the intranet switch. It is disabled, with an explanation, when `intranet_available` is false (FR-026). Sequential after T059
- [X] T086 [P] [US6] Create `frontend/discourse/app/components/embeddable-hosts/feed-status.gjs` showing the last check time, HTTP status, entry count, the first 2,000 characters of the response, the error, and the "stopped at limit" message (FR-030, Story 6 AC4–5). Use `{{}}` escaping, never `@html`
- [X] T087 [US6] Render `<FeedStatus>` in `frontend/discourse/app/components/embeddable-hosts/host-page.gjs`. Sequential after T058 and T086

**Checkpoint**: New articles appear within the polling interval. Failures are visible to the host team.

---

## Phase 9: User Story 7 - Host teams see their readers and activity without their contact details (Priority: P3)

**Goal**: Team members see per-article comment counts and 30-day active commenters. They download a commenter CSV with public profile columns only.

**Independent Test**: Generate comments from three readers in a 30-day window. Confirm the host page counts match. Download the commenter CSV and confirm one row per reader, the agreed columns, and no email or IP column.

### Tests for User Story 7

- [X] T088 [P] [US7] Create `spec/services/embed_conversations/commenter_export_spec.rb`: the header and columns are exactly `username,name,avatar_url,comments_count,last_commented_at`; one row per reader in the period; `from` and `to` are required and capped at 366 days; the `UserHistory` entry carries host and period, not rows (FR-035, FR-036)
- [X] T089 [P] [US7] Create `spec/services/embed_conversations/article_stats_spec.rb`: per-article counts and distinct active commenters for the default 30 days and an explicit range (FR-032)
- [X] T090 [P] [US7] Extend `spec/requests/embeddable_hosts_controller_spec.rb` (US7 part): the articles endpoint; CSV headers and `Content-Disposition`; the `embed_commenter_export` entry; no email or IP key in any host-page JSON (FR-034, SC-009)

### Implementation for User Story 7

- [X] T091 [P] [US7] Create `app/services/embed_conversations/article_stats.rb`: `comments_count` and `active_commenters` per article for `from` and `to` (default last 30 days, maximum 366). Uses posts joined to `topic_embeds` whose embed host equals `EmbeddableHost.host`. Public topic fields only (FR-032, research.md D14)
- [X] T092 [P] [US7] Create `app/services/embed_conversations/commenter_export.rb`: streams a CSV with the columns above, one row per commenter in the period. Writes `embed_commenter_export` to `UserHistory` with host and period only (FR-035, FR-036, research.md D14)
- [X] T093 [US7] Add `articles` (GET `/embeddable-hosts/:id/articles`) and `commenters` (GET `/embeddable-hosts/:id/commenters.csv`) actions to `app/controllers/embeddable_hosts_controller.rb` and their routes. Sequential after T083
- [X] T094 [US7] Add `comments_last_30_days` and `active_commenters_last_30_days` to the host payload in `app/serializers/embeddable_host_serializer.rb` (FR-032). Sequential after T084
- [X] T095 [P] [US7] Create `frontend/discourse/app/components/embeddable-hosts/commenter-export.gjs`: FormKit date range and a download link to the CSV endpoint (FR-035)
- [X] T096 [US7] Add a per-article stats table (`d-table`) and the commenter export to `frontend/discourse/app/components/embeddable-hosts/host-page.gjs`. Sequential after T087 and T095

**Checkpoint**: Reporting and export work, and contain no contact details.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Notices, performance and off-state checks, validation, and lint

- [X] T097 Add the GA admin notice (FR-040): a problem check that flags sites with embeddable hosts that have no team. Follow the existing admin problem-check pattern (research.md D15)
- [X] T098 [P] Extend `spec/requests/embed_controller_spec.rb` with a query-count check for the comments page, for anonymous and signed-in readers, against the current embed (SC-004, SC-005, research.md D19)
- [X] T099 [P] Add a spec that with `embed_conversations_enabled` off the embed behaves as before, new routes return 404, and no feed checks are enqueued (FR-037, SC-010). Place it in `spec/requests/embed_controller_spec.rb`
- [ ] T100 Run the "Test commands" in `quickstart.md`, fix failures, and record results in the task notes
- [ ] T101 Check that new core comments and docs name no plugin (CLAUDE.md), and that the decisions marked Review in research.md (D9, D13, D16, D17, D3, D7) match what was built
- [ ] T102 Run `bin/lint --fix --recent` once implementation is complete, before handing off

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **US1, US2, US3, US4** (P1): Start after Phase 2. US2's continue button extends US1's comment box (T040)
- **US5, US6** (P2): Start after Phase 2. US5 extends the comment controller and view from US1 (T068–T070). US6 extends the host controller from US3 (T083)
- **US7** (P3): Depends on US3's host controller and serializer (T093, T094)
- **Polish**: Depends on the stories that are being shipped

### Shared-file sequencing

Several tasks edit the same file and are not marked `[P]`, so they run in order:

- `app/models/embeddable_host.rb`: T008 → T009 → T049
- `app/controllers/embed_controller.rb`: T028 → T068 → T069
- `app/views/embed/comments.html.erb`: T027 → T070
- `public/javascripts/embed-conversations.js`: T026 → T040
- `app/controllers/embeddable_hosts_controller.rb`: T051 → T052 → T083 → T093
- `app/serializers/embeddable_host_serializer.rb`: T053 → T084 → T094
- `frontend/.../settings-form.gjs`: T059 → T085
- `frontend/.../host-page.gjs`: T058 → T087 → T096
- `config/routes.rb`: each route edit is applied after the previous one in the same phase

### Within each user story

- Tests are written with the implementation they cover. They are not a test-first gate
- Services before controllers, controllers before the embed or Ember UI that calls them
- Story complete before the next priority starts

### Parallel Opportunities

- Setup: T002 and T003 in parallel
- Foundational: migrations T005 and T006 in parallel with T004; models T010 and T011; token T013, T014 and store T015; the controller spec T019 after T018
- US1: T020 and T021 in parallel; T023 and T024 in parallel
- US2: T032, T033 and T034 in parallel
- US3: T041–T046 in parallel; T047 in parallel with the tests; T056, T058 and T060 in parallel
- US4: T063 and T064 in parallel
- US6: T073–T077 in parallel; T078, T079 and T086 in parallel
- US7: T088–T090 in parallel; T091, T092 and T095 in parallel
- Stories US1–US4 can be staffed in parallel after Phase 2, as long as the shared-file sequencing above is respected

### Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "T020 Create spec/services/embed_conversations/create_comment_spec.rb"
Task: "T021 Create spec/requests/embed_comments_controller_spec.rb"

# Independent services together:
Task: "T023 Create app/services/embed_conversations/update_comment.rb"
Task: "T024 Create app/services/embed_conversations/delete_comment.rb"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US1
4. **STOP and VALIDATE**: sign in as a host reader, post, and check the visitor view
5. Demo if ready. The admin must still name a team for moderation and team self-service to work (US3)

### Incremental Delivery

1. Setup + Foundational: reader sign-in works, no UI yet
2. US1: commenting in the embed (MVP)
3. US2: one identity and "Open full discussion"
4. US3: host team self-service
5. US4: team moderation
6. US5 and US6: members-only articles, feeds
7. US7: reporting and export
8. Polish

### Feature rollout

Everything ships behind `embed_conversations_enabled` (off by default). Commenting stays off per host until a team member or admin turns it on (FR-038).

---

## Notes

- `[P]` tasks touch different files and have no dependencies on incomplete tasks
- `[Story]` maps each task to its user story for traceability
- Reader sign-in (FR-001–FR-007) is in Phase 2 because US1 cannot run without it. This is a deliberate split from the spec's US2 label
- Group owners add and remove team members through existing group management (FR-022). No task is needed
- Open decisions carried from research.md need confirmation before merge: D9, D13, D16, D17, D3, D7

## Task generation decisions

Recorded because no reviewer was available during generation:

1. **Tests included**: the spec does not ask for TDD. plan.md lists the spec files, so tests are included in story phases without a test-first gate
2. **Reader sign-in in Phase 2**: FR-001–FR-007 is needed by US1 and US2 alike. US2's own phase covers identity behaviour (avatars, continue, refusals)
3. **Continue endpoints**: research.md D9 relies on `/embed/continue`, which `contracts/embed-api.md` does not define. T038 adds it to the contract
4. **Moderation (US4)** reuses the existing category-moderator path. Its tasks verify behaviour and change code only if a spec fails
5. **Constrained fields** are cited to `data-model.md` by `table.field` in the tasks that implement them: T004–T006 (columns and indexes), T008–T010 (model validations and link invariant), T013 and T002 (token and setting rules), T016 (link identity) and T078 (feed excerpt)

## Implementation notes (speckit-implement run)

Nothing was run. This environment has no Ruby, Bundler, PostgreSQL, Redis or node_modules. Ruby, Glimmer and spec files were checked by reading only. `public/javascripts/embed*.js` pass `node --check`.

- **Open, not done**: T073 and T078 (intranet private-address fetch). `FinalDestination.with_url_policy` only restricts redirects; a private address for one host needs a per-host allowance in the SSRF detector. That change needs the SSRF review D13 asks for, so it was not made. Intranet hosts still refuse private addresses.
- **Open, not run**: T100 (quickstart test commands) and T102 (`bin/lint --fix --recent`). Both need the toolchain above.
- **Open, decision needed**: T101. The plugin-name check passed on added lines. D13 is not built as written (see above), so the cross-check is incomplete.
- **Hand-edited**: `db/structure.sql` for the three new tables, the new `embeddable_hosts` columns and the three schema versions. Regenerate with `bin/rake db:migrate` when a database is available and diff the result.
- **Core files changed beyond the feature's own files**: `lib/middleware/anonymous_cache.rb` (requests with `X-Embed-Reader-Session` skip the shared cache, FR-018), `lib/guardian.rb` (include the host guardian), `app/models/problem_check.rb` (GA problem check, T097), `app/models/user_history.rb`, `app/services/staff_action_logger.rb`.
- **D9 (Review)**: implemented as written. `POST /embed/continue` and `GET /embed/continue` create a forum login on an explicit top-level click, which conflicts with FR-007 as worded. Needs reviewer sign-off.
- **Continue login**: suspended and inactive accounts are refused with the forum's own message. Silenced accounts are not refused, matching the forum's password login; T037 asked for a silenced check, so this needs a decision.
- **Moderation (T063–T066)**: category moderation groups are off by default (`enable_category_group_moderation`). Team moderation has no effect until an admin enables it. Core also gives trust-level-4 group moderators close, pin and archive rights on every visible topic, which is outside the category scope. Hide, pin and unlist actions are not written to the staff action log. These are pre-existing core behaviours and were not changed.
- **Stopped at limit**: derived from the first sentence of `feed_last_error` (`EmbeddableHosts::PollFeed`). Changing that message breaks the flag.
- **Deleting a host** withdraws its moderation grants in `before_destroy` (not `after_destroy`), because cascade deletes would otherwise remove the grant rows first.
- **Tokens and sessions**: the host supplies the reader token through `DiscourseEmbed.readerToken` or `DiscourseEmbed.setReaderToken()`. The contract did not define this source.
