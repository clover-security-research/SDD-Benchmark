---

description: "Task list for Embedded Conversations"
---

# Tasks: Embedded Conversations

**Input**: Design documents from `/specs/001-embedded-conversations/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md requires a failing-first spec for each security-critical invariant and names RSpec, QUnit and type tests as part of the work, so every story has test tasks that are written before its implementation.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Rails monolith with an Ember frontend, feature built in core (plan.md, "Structure Decision").
- Backend: `app/`, `lib/`, `config/`, `db/migrate/`; specs under `spec/`.
- Frontend: `frontend/discourse/app/`, `frontend/discourse/admin/`, `frontend/discourse/scripts/js/`; QUnit under `frontend/discourse/tests/`; type tests under `frontend/discourse/type-tests/models/`.
- Host-side embed script: `public/javascripts/embed.js`.
- References used in tasks: **R*n*** = decision in `research.md`; **FR-*nnn*** / **SC-*nnn*** = `spec.md`; field citations are written `data-model.md` → `table.column`, and that document is the canonical source for every constraint on the field (type, length, nullability, default, enum values, validation). Tasks do not restate those constraints.

## Rules for every task

- Follow `CLAUDE.md`. Load the named repository skill before the matching kind of work: `.skills/discourse-migration` (migrations), `.skills/discourse-service-authoring` (services), `.skills/discourse-site-settings` (settings), `.skills/discourse-writing-rspec-tests`, `.skills/discourse-writing-js-tests`, `.skills/discourse-frontend-conventions`, `.skills/discourse-writing-typescript`, `.skills/discourse-writing-html-css`.
- Do not touch any path in the **JSON:API Kit** section of `CODEOWNERS`. New endpoints are conventional controllers and serializers.
- Every new code path starts with the `embed_conversations_enabled` check (FR-001); with it off, behaviour is exactly today's.
- Never pass a sign-in key, reader token, reader session or hand-over code to a logger, a URL, a job argument or a staff action log entry (FR-009, FR-061).
- Run `bin/lint --fix` once, at the end (T128), not after each task.

## Decisions made while generating these tasks

Nobody was available to answer questions; these were decided here and should be confirmed with the decisions already listed in `research.md` ("Decisions to confirm").

1. **Tests are included** (see **Tests** above).
2. **Story phases follow spec.md priority order (US1 … US7), not plan.md's delivery order**, which builds the host page (US4) before reader commenting (US1). To keep US1 implementable first, the key pair and the host's key state transitions are Foundational (T012, T013); US1 specs create keys through the model. An end-to-end manual run of US1 before US4 exists needs a key generated from a Rails console (`EmbeddableHost#generate_reader_key!`) and `commenting_enabled` set there. Teams that prefer plan.md's order can do Phase 6 before Phase 3; nothing in Phase 3 depends on it.
3. **US1 alone must already be safe**: until US2 lands, a token whose email belongs to an existing account yields a visitor and creates nothing (T034). US2 replaces that branch with the confirmation flow.
4. **Path corrections to plan.md**: `user_destroyer.rb`, `user_anonymizer.rb` and `user_merger.rb` live in `app/services/`, not `lib/`. Tasks use the real paths.
5. **Table placement**: `embed_reader_links` is created in US1 (first story that needs it) and `embeddable_host_feed_checks` in US6 (only story that writes it). All new `embeddable_hosts` columns, including the ones first used by later stories, are added in one Foundational migration so the table is altered once.
6. **Admin "Intranet host" field** is delivered in US6 with the fetch exception it controls; until then the column keeps its default and no code reads it.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, audit action ids and log filtering that every later phase relies on

- [X] T001 Add the six site settings listed in data-model.md → "Settings" (`embed_conversations_enabled`, `embed_reader_token_max_age_hours`, `embed_feed_poll_minutes`, `embed_comment_box_min_trust_level`, `embed_reader_accounts_per_host_per_hour`, `embed_reader_link_confirmations_per_host_per_hour`) to the `embedding` section of `config/site_settings.yml` with the types, defaults, bounds, `area` and hidden flags given there (R16), and their descriptions in `config/locales/server.en.yml`
- [X] T002 [P] Add `allow_embed_intranet_hosts` (data-model.md → "Settings", default false) to `config/global_settings.yml` with a comment explaining why an operator would enable it (R13, FR-056)
- [X] T003 [P] Add `reader_token`, `handover_code` and `private_key` to the filtered parameters in `config/initializers/filter_parameter_logging.rb` (R3)
- [X] T004 [P] Append the seven actions listed in data-model.md → "Audit (`user_histories`)" to `UserHistory.actions` and `UserHistory.staff_actions` in `app/models/user_history.rb` (new ids appended, none renumbered) and add their display names under the staff action log keys in `config/locales/client.en.yml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Host columns, the "article of a host" relation, the host's key state, and the admin-only team field. Every story reads at least one of these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation (write first, confirm they fail)

- [X] T005 [P] Extend `spec/models/embeddable_host_spec.rb`: validations for data-model.md → `embeddable_hosts.team_group_id`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url` and the public-key columns; team is nullified when its group is destroyed; key state transitions generate / rotate / revoke exactly as data-model.md → "Key state transitions" (previous key expiry, `reader_session_generation` increment, private key not persisted anywhere on the record)
- [X] T006 [P] Extend `spec/models/topic_embed_spec.rb`: `TopicEmbed.import` sets data-model.md → `topic_embeds.embeddable_host_id` to the row returned by `EmbeddableHost.record_for_url`; a `topic_embeds` row created through `PostCreator`'s `embed_url` option leaves it null; it is cleared when the host is deleted and re-evaluated when the host's `host` or `allowed_paths` changes (R6)
- [X] T007 [P] Add `spec/lib/embed_reader/key_pair_spec.rb`: generates a P-256 pair, returns PEM private and public halves, the public half verifies an ES256 signature made with the private half
- [X] T008 [P] Extend `spec/requests/admin/embeddable_hosts_controller_spec.rb`: an admin can set and clear `team_group_id`; an automatic group is rejected with 422; the change is written to the staff action log as `embeddable_host_team_change`; non-admins are refused as today; the serialized host contains `team_group_id`, `commenting_enabled`, `has_reader_key` and never a key column
- [X] T009 [P] Add `spec/jobs/backfill_topic_embed_hosts_spec.rb`: rows whose URL matches a host and whose first post is owned by the import identity are assigned; matching rows owned by anyone else stay null (R6, K6)

### Implementation of the foundation

- [X] T010 Create the migration `db/migrate/<timestamp>_add_conversation_columns_to_embeddable_hosts.rb` adding every column of data-model.md → "`embeddable_hosts` (existing)": `embeddable_hosts.team_group_id` (indexed), `embeddable_hosts.commenting_enabled`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url`, `embeddable_hosts.intranet`, `embeddable_hosts.reader_key_public`, `embeddable_hosts.reader_key_created_at`, `embeddable_hosts.previous_reader_key_public`, `embeddable_hosts.previous_reader_key_expires_at`, `embeddable_hosts.reader_session_generation`, each with the type, nullability and default defined there
- [X] T011 [P] Create the migration `db/migrate/<timestamp>_add_embeddable_host_id_to_topic_embeds.rb` adding data-model.md → `topic_embeds.embeddable_host_id` with its index, built the way the migration skill requires for a large existing table
- [X] T012 [P] Implement `EmbedReader::KeyPair` in `lib/embed_reader/key_pair.rb`: generate an ECDSA P-256 pair and parse/validate a stored public key (R1); no other code may construct keys
- [X] T013 Extend `app/models/embeddable_host.rb` (depends on T010, T012): `belongs_to :team_group`; the validations in data-model.md → "`embeddable_hosts` (existing)" → "Validation" for `embeddable_hosts.team_group_id`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url`, `embeddable_hosts.reader_key_public` and `embeddable_hosts.previous_reader_key_public`; `has_reader_key?`; `generate_reader_key!` (returns the private PEM once, stores only the public half, moves an existing key to `embeddable_hosts.previous_reader_key_public` with `embeddable_hosts.previous_reader_key_expires_at`), `revoke_reader_key!` (clears both keys, increments `embeddable_hosts.reader_session_generation`) and `reader_verification_keys` (current, plus previous while unexpired); add the nullifying association from `app/models/group.rb`
- [X] T014 Extend `app/models/topic_embed.rb` (depends on T011): `belongs_to :embeddable_host`; set data-model.md → `topic_embeds.embeddable_host_id` inside `TopicEmbed.import` from the resolved host only; add `TopicEmbed.article_of?(topic, host)` and an `articles_of(host)` scope implementing the definition under data-model.md → "`topic_embeds` (existing)"; in `app/models/embeddable_host.rb` nullify on destroy and re-evaluate the host's rows when `host` or `allowed_paths` changes
- [X] T015 [P] Implement `Jobs::BackfillTopicEmbedHosts` in `app/jobs/regular/backfill_topic_embed_hosts.rb` (batched, idempotent, rules from R6), arrange for it to run once after deploy in the way the migration skill prescribes for post-deploy backfills, and add a `topic_embeds:attach_unassigned` review task in `lib/tasks/topic_embeds.rake` for the rows it leaves unassigned
- [X] T016 [P] Add `log_embeddable_host_team_change(host, old_group, new_group)` to `app/services/staff_action_logger.rb` recording actor, `host: <host>` context and the previous and new group (data-model.md → "Audit (`user_histories`)")
- [X] T017 Extend `app/controllers/admin/embeddable_hosts_controller.rb` to accept `team_group_id` (admin only, as the rest of the controller) and log changes with T016; extend `app/serializers/embeddable_host_serializer.rb` with `team_group_id`, `commenting_enabled`, `has_reader_key` per `contracts/host-page-api.md` → "Admin (existing endpoints, extended)" and data-model.md → "Never serialized"
- [X] T018 [P] Add the same four fields plus `intranet` to the host `Fields` interface in `frontend/discourse/admin/models/embedding.ts` and cover them in a new type test `frontend/discourse/type-tests/models/admin-embedding-test.ts` (data-model.md → "Frontend types")
- [X] T019 Add a team group chooser (non-automatic groups only, clearable, shown only when `embed_conversations_enabled` is on) to `frontend/discourse/admin/components/admin-embedding-host-form.gjs` using FormKit and ui-kit primitives, with its strings in `config/locales/client.en.yml`; extend the page object `spec/system/page_objects/pages/admin_embedding_host_form.rb` and `spec/system/admin_embeddable_hosts_spec.rb` to set and clear a team

**Checkpoint**: Foundation ready — a host can have a team and a key, and article topics know their host. User story work can begin.

---

## Phase 3: User Story 1 - A host reader comments under the article (Priority: P1) 🎯 MVP

**Goal**: A reader signed in on the host site sees "Commenting as …" under the embedded comments, posts, edits and deletes their own comments without leaving the article; a visitor sees **Sign in to comment**.

**Independent Test**: With commenting on for one host and a valid reader token for a brand-new reader, load an article, post a comment, and confirm it appears immediately in the embed and on the forum topic under a newly created account. Without a token, confirm the embed is read-only and offers **Sign in to comment**. (quickstart.md scenarios 2–5)

### Tests for User Story 1 (write first, confirm they fail) ⚠️

- [X] T020 [P] [US1] Add `spec/lib/embed_reader/token_verifier_spec.rb` covering every check in R2 one at a time (expired; `alg` `HS256` and `none`; wrong key; previous key inside and outside the grace hour; `host` of another row; lifetime over `embed_reader_token_max_age_hours`; `iat` in the future beyond 60 s; each required claim missing or mistyped; `sub` over the limit in data-model.md → `embed_reader_links.external_reader_id`; feature off; host without a key) and that every failure returns the same "no reader" result (security invariant 1)
- [X] T021 [P] [US1] Add `spec/lib/embed_reader/session_spec.rb`: only the SHA-256 of the session token is stored; TTL equals the token's remaining life; lookup fails when the host's generation changed, the link is not `active`, the account is no longer in good standing or the feature is off (data-model.md → "Ephemeral records (Redis)" → Reader session)
- [X] T022 [P] [US1] Add `spec/models/embed_reader_link_spec.rb` and `spec/fabricators/embed_reader_link_fabricator.rb`: uniqueness on data-model.md → `embed_reader_links.embeddable_host_id` + `embed_reader_links.external_reader_id` (same reader id on two hosts does not collide), the enum in `embed_reader_links.state`, `embed_reader_links.user_id` immutable after creation, deletion with host and user
- [X] T023 [P] [US1] Add `spec/services/embed_reader/authenticate_spec.rb`: first use with an unknown email creates one account and an `active` link with data-model.md → `embed_reader_links.account_created_by_host` true (name, suggested username never derived from the email, avatar queued); the new account has no confirmed email, no automatic or domain-based group, no staff flag and redeems no invite (FR-012); second use returns the same account even with a different email and leaves the account's email unchanged (FR-016); an email belonging to any existing account yields a visitor and creates nothing; screened email, blocked domain or reserved username yields a visitor; per-host account-creation and per-IP limits yield a visitor (FR-018); restricted-sign-up sites get an inactive account (R5)
- [X] T024 [P] [US1] Add `spec/services/embed_reader/create_comment_spec.rb`: succeeds for an article of the session's host in a category the reader cannot post in (the one waived check); refuses with the identical generic not-found outcome and no topic data for another host's article, an ordinary topic, a personal message, a deleted topic, a topic whose `topic_embeds` row has a null host, and a topic the reader cannot read (SC-006, security invariant 4); refuses with an explanation when commenting is off, the topic is closed or archived, the account is silenced or suspended or below `embed_comment_box_min_trust_level`; goes through approval queue, watched words, rate limits and length limits unchanged; rejects raw containing `upload://`
- [X] T025 [P] [US1] Add `spec/services/embed_reader/update_comment_spec.rb` and `spec/services/embed_reader/destroy_comment_spec.rb`: own comment within the forum's edit/delete rules succeeds; another reader's comment, a post on a topic that is not an article of the session's host, and an expired edit window are refused (FR-028)
- [X] T026 [P] [US1] Add `spec/lib/guardian/embed_comment_waiver_spec.rb`: a guardian built with `embed_comment_topic_id` passes the category-permission branch of `can_create_post?` for that topic only; `can_see?`, `can_create_topic?`, `can_edit_post?` and `can_create_post?` on any other topic are unchanged; a guardian without the option is unchanged (FR-025)
- [X] T027 [P] [US1] Add `spec/requests/embed/reader_controller_spec.rb` for `POST /embed/reader/session`, `GET /embed/reader/state`, and `POST`/`PUT`/`DELETE /embed/reader/comments` against the status and body tables in `contracts/embed-reader-api.md`: every response is `Cache-Control: no-store`; all endpoints are 404 with the feature off; `host_id`, `reader_id` and `user_id` parameters are ignored; forum cookies are ignored; a created comment returns `comments_html` containing it; a held comment returns 202
- [X] T028 [P] [US1] Add to `spec/requests/embed/reader_controller_spec.rb` a "session is embed-only" group: the `Discourse-Embed-Session` header sent to `/latest.json`, `/posts.json`, `/session/current.json` and a MessageBus poll is treated as anonymous and never sets `current_user` (FR-008, security invariant 2)
- [X] T029 [P] [US1] Extend `spec/requests/embed_controller_spec.rb`: with the feature off or host commenting off the `/embed/comments` body is byte-for-byte today's output (SC-014); with both on it contains the comment-box shell, the **Sign in to comment** control pointing at the stored sign-in URL, the expected parent origin and the topic id, and nothing that differs between two requests; with `embed_any_origin` the shell is omitted (R14)
- [X] T030 [P] [US1] Add `spec/system/embed_conversations_spec.rb` with a page object in `spec/system/page_objects/pages/embed_conversations.rb`: a host page on another origin passes a token, the reader sees "Commenting as", posts and sees the comment without a reload, edits it, deletes it; a visitor sees **Sign in to comment**; the token never appears in the iframe `src`

### Implementation for User Story 1

- [X] T031 [US1] Create the migration `db/migrate/<timestamp>_create_embed_reader_links.rb` with every column and index of data-model.md → "`embed_reader_links`": `embed_reader_links.embeddable_host_id`, `embed_reader_links.external_reader_id`, `embed_reader_links.user_id`, `embed_reader_links.state`, `embed_reader_links.account_created_by_host`, `embed_reader_links.confirmation_token_hash`, `embed_reader_links.confirmation_sent_at`, `embed_reader_links.confirmed_at`, `embed_reader_links.avatar_url_hash`, `embed_reader_links.last_seen_at`, `embed_reader_links.last_handover_at`, and the four indexes listed under "Indexes"
- [X] T032 [US1] Create `app/models/embed_reader_link.rb` (depends on T031): associations, the enum from data-model.md → `embed_reader_links.state`, validations for `embed_reader_links.external_reader_id` and `embed_reader_links.user_id`, and the rules under data-model.md → "`embed_reader_links`" → "Rules" (only `active` establishes identity; `user_id` never changes); add `has_many :embed_reader_links` with deletion to `app/models/embeddable_host.rb` and `app/models/user.rb`
- [X] T033 [P] [US1] Implement `EmbedReader::TokenVerifier` in `lib/embed_reader/token_verifier.rb`: takes the already-resolved `EmbeddableHost` row and the token, verifies with ES256 pinned against `reader_verification_keys`, applies every check in R2 in order, and returns either the claims or a single undifferentiated failure
- [X] T034 [P] [US1] Implement `EmbedReader::Session` in `lib/embed_reader/session.rb` per R4 and data-model.md → "Ephemeral records (Redis)" → Reader session: `create(link:, expires_at:)` returning the raw token once, `find(raw_token)` re-checking feature, host generation (data-model.md → `embeddable_hosts.reader_session_generation`), link state and account standing on every call; it is not referenced from `lib/auth/default_current_user_provider.rb`
- [X] T035 [US1] Implement the `EmbedReader::Authenticate` service in `app/services/embed_reader/authenticate.rb` (depends on T032–T034): resolve the host from `embed_url` or the topic's `topic_embeds.embeddable_host_id`, never from a claim or host id parameter (R2); verify; resolve the link per R5 cases 1, 2 and 4; for an email that belongs to an existing account create nothing and return `visitor` (extended by US2); apply the per-IP exchange limit and the per-host account limit `embed_reader_accounts_per_host_per_hour`; update data-model.md → `embed_reader_links.last_seen_at` at most once a day; return `signed_in` with a session or `visitor`
- [X] T036 [US1] Add host-created account creation to `app/services/embed_reader/authenticate.rb` as a dedicated step: username from `UserNameSuggester` using the name only, account created with no confirmed email token and no invite redemption, normal `User` validations honoured, `active: false` (and unapproved) on restricted-sign-up sites, avatar from the token enqueued through the existing `Jobs::DownloadAvatarFromUrl` only for accounts with `account_created_by_host` and only when data-model.md → `embed_reader_links.avatar_url_hash` changed (FR-011, FR-012, FR-015, FR-017)
- [X] T037 [P] [US1] Close risk K1 for host-created inactive accounts: in the activation and password-reset confirmation paths of `app/controllers/users_controller.rb` and `app/controllers/session_controller.rb`, make an inactive account that exists only through an `account_created_by_host` link pass the same gates as a new registration (invite-only, registrations closed, approval), with request specs in `spec/requests/users_controller_spec.rb`
- [X] T038 [P] [US1] Maintain link lifecycle in `app/services/user_destroyer.rb`, `app/services/user_anonymizer.rb` and `app/services/user_merger.rb` and on admin deactivation (destroy, destroy, move, set `revoked`) per data-model.md → "`embed_reader_links`" → "Rules", with cases added to `spec/services/user_merger_spec.rb`, `spec/services/user_anonymizer_spec.rb` and `spec/services/user_destroyer_spec.rb`
- [X] T039 [US1] Add the `embed_comment_topic_id` guardian option to `lib/guardian.rb` and consult it in exactly one place, the category-permission branch of `can_create_post?` in `lib/guardian/post_guardian.rb` (R7); do not use `skip_guardian` or `skip_validations` anywhere in this feature
- [X] T040 [US1] Implement `EmbedReader::CreateComment` in `app/services/embed_reader/create_comment.rb` (depends on T034, T039): contract for `topic_id` and `raw`; the ordered checks of R7 with a single generic not-found failure up to and including the read check; creation through `NewPostManager` with the reader's guardian carrying `embed_comment_topic_id`; reject `upload://`; return the post or the pending result
- [X] T041 [P] [US1] Implement `EmbedReader::UpdateComment` in `app/services/embed_reader/update_comment.rb` and `EmbedReader::DestroyComment` in `app/services/embed_reader/destroy_comment.rb` using `PostRevisor` / `PostDestroyer` with the reader's ordinary guardian after re-checking ownership and article scope (R7)
- [X] T042 [US1] Create `app/controllers/embed/reader_controller.rb` with `session`, `state`, `create_comment`, `update_comment`, `destroy_comment` actions and their routes in `config/routes.rb` exactly as `contracts/embed-reader-api.md` → "Reader endpoints": reads identity only from the `Discourse-Embed-Session` header via `EmbedReader::Session`, never calls `discourse_expires_in`, sets `Cache-Control: no-store`, returns 404 when the feature is off, dispatches to the services and maps their failures to the documented statuses; `state` returns `reader`, `can_comment`, `cannot_comment_reason`, `own_posts` and `private_comments: false` (made real in US3)
- [X] T043 [US1] Add a reader-rendered comment list partial `app/views/embed/_comment_list.html.erb` (extracted from `app/views/embed/comments.html.erb` without changing that page's output) and use it for `comments_html` in `app/controllers/embed/reader_controller.rb`, rendered with the reader's guardian and the existing `embed_post_limit` (FR-027)
- [X] T044 [US1] Extend `EmbedController#comments` in `app/controllers/embed_controller.rb` and `app/views/embed/comments.html.erb` with a reader-agnostic partial `app/views/embed/_comment_box.html.erb`: rendered only when the feature and the matched host's `commenting_enabled` are on and an exact parent origin can be derived (R14); carries the topic id, the expected parent origin and the **Sign in to comment** link (`href` = data-model.md → `embeddable_hosts.sign_in_url`, `target="_top" rel="noopener nofollow"`); loads `js/embed-reader` from `app/views/layouts/embed.html.erb` only in that case; nothing reader-specific is rendered (R8)
- [X] T045 [P] [US1] Extend `public/javascripts/embed.js`: `DiscourseEmbed.readerToken`, `DiscourseEmbed.setReaderToken(token)`, `DiscourseEmbed.onSignIn`; answer `discourse-embed-ready` with `discourse-reader-token` using the forum's exact origin as target; accept new message types only when `event.origin` equals the forum origin and `event.source` is the iframe window; never add the token to the iframe URL; leave `discourse-resize` / `discourse-scroll` handling untouched (`contracts/host-integration.md`, R3, R14)
- [X] T046 [US1] Create `frontend/discourse/scripts/js/embed-reader.js` (vanilla, registered as a standalone entrypoint the same way as `frontend/discourse/scripts/js/embed-application.js`, and covered in `spec/system/standalone_scripts_spec.rb`): exact-origin handshake, token exchange by POST body, session token held in a variable only, `GET /embed/reader/state`, render "Commenting as", submit / edit / delete with the returned `comments_html`, pending and refusal messages, `discourse-sign-in` when the page registered `onSignIn`, `discourse-reader-state` back to the page; all reader-supplied values inserted as text, server-cooked HTML only from `comments_html`
- [X] T047 [P] [US1] Add comment-box styles (BEM) to `app/assets/stylesheets/embed.scss` and the embed strings ("Commenting as", "Sign in to comment", pending, trust-level note, refusal messages) to `config/locales/server.en.yml`, sentence case with placeholders

**Checkpoint**: User Story 1 is functional and testable on its own — new readers comment; existing members are still visitors.

---

## Phase 4: User Story 2 - One identity on the host site and the forum (Priority: P1)

**Goal**: A reader whose email belongs to an existing member is linked to that account after the owner confirms once; staff accounts link only from the forum; **Open full discussion** opens the forum signed in through a one-time hand-over.

**Independent Test**: Use a reader token carrying the email of an existing member; verify no second account is created, that nothing can be posted as the member before the member confirms, and that after confirmation comments and **Open full discussion** use the existing account. (quickstart.md scenarios 6–7)

### Tests for User Story 2 (write first, confirm they fail) ⚠️

- [X] T048 [P] [US2] Extend `spec/services/embed_reader/authenticate_spec.rb`: ordinary existing account → `pending_confirmation` link, one mail to the account's primary address, result `pending_confirmation` with no session and no account data; admin or moderator account → `pending_staff`, no mail; suspended, staged, inactive or anonymised account → no link, visitor; one mail per (host, account) per 24 h and the per-host limit `embed_reader_link_confirmations_per_host_per_hour`; pending, staff and restricted cases are indistinguishable to the client (K2); nothing can be posted or read as the account while pending (security invariant 3)
- [X] T049 [P] [US2] Add `spec/services/embed_reader/confirm_link_spec.rb` and `spec/services/embed_reader/disconnect_link_spec.rb`: token single use, stored hashed (data-model.md → `embed_reader_links.confirmation_token_hash`), valid 24 h from `embed_reader_links.confirmation_sent_at`; confirm sets `active` and `embed_reader_links.confirmed_at`; reject removes the link; a `pending_staff` link confirms only for the signed-in staff member with a recently confirmed session; disconnect sets `revoked` and ends that reader's sessions
- [X] T050 [P] [US2] Add `spec/lib/embed_reader/handover_store_spec.rb` and `spec/services/embed_reader/redeem_handover_spec.rb`: code stored hashed for 60 s bound to user, host and topic, consumed atomically (second redemption fails); sign-in refused for every case listed in R9 (admin, moderator, TOTP, security key, suspended, inactive, staged, awaiting approval, site sign-in restrictions, link not `active`, browser signed in as a different account); same-account browser keeps its session
- [X] T051 [P] [US2] Extend `spec/requests/embed/reader_controller_spec.rb` (`POST /embed/reader/handover`: requires a session and an article of its host, rate limited, 404 otherwise) and `spec/requests/embed_controller_spec.rb` (`GET`/`POST /embed/handover`, `GET`/`POST /embed/reader-links/confirm/:token`: the three redirect outcomes in `contracts/embed-reader-api.md`, the GET pages change nothing, a replayed code signs nobody in, the code never appears in a URL)
- [X] T052 [P] [US2] Extend `spec/requests/users_controller_spec.rb` for `GET /u/:username/embed-reader-links.json` and `PUT`/`DELETE /u/:username/embed-reader-links/:id`: only the member themself or an admin; the payload carries host name, state and dates only; and extend `spec/mailers/user_notifications_spec.rb` for the confirmation mail (names the host, states that the site will be able to sign them in)
- [X] T053 [P] [US2] Extend `spec/system/embed_conversations_spec.rb`: existing member sees the "check your email" state, confirms on the forum, then comments under their existing username; **Open full discussion** opens the topic signed in for an ordinary member and not signed in for a two-factor account

### Implementation for User Story 2

- [X] T054 [US2] Replace the "existing account → visitor" branch in `app/services/embed_reader/authenticate.rb` with R5 cases 3 and 5: create `pending_staff` or `pending_confirmation` links, generate and hash the confirmation token (data-model.md → `embed_reader_links.confirmation_token_hash`, `embed_reader_links.confirmation_sent_at`), apply the per-host and per-(host, account) mail limits, and return the neutral `pending_confirmation` state
- [X] T055 [P] [US2] Add the reader-link confirmation mail to `app/mailers/user_notifications.rb` with a template `app/views/user_notifications/embed_reader_link_confirmation.html.erb` (and text part) and its strings in `config/locales/server.en.yml`
- [X] T056 [P] [US2] Implement `EmbedReader::ConfirmLink` in `app/services/embed_reader/confirm_link.rb` and `EmbedReader::DisconnectLink` in `app/services/embed_reader/disconnect_link.rb` following data-model.md → "`embed_reader_links`" → "State transitions" (sets `embed_reader_links.state` and `embed_reader_links.confirmed_at`; staff confirmation requires a recently confirmed session)
- [X] T057 [US2] Add `confirm_reader_link` (GET page, POST decision) to `app/controllers/embed_controller.rb` with views `app/views/embed/confirm_reader_link.html.erb` and routes in `config/routes.rb` per `contracts/embed-reader-api.md` → "Link confirmation (forum side)"; the POST is CSRF-protected and only the POST changes state
- [X] T058 [US2] Add the member's reader-link endpoints (list, confirm, disconnect) to `app/controllers/users_controller.rb`, create `app/serializers/embed_reader_link_serializer.rb` (host name, state, dates — no reader id of other hosts, no email), and add the routes to `config/routes.rb`
- [X] T059 [US2] Add a "Connected sites" section to `frontend/discourse/app/templates/preferences/account.gjs` backed by a new component `frontend/discourse/app/components/user-preferences/embed-reader-links.gjs` (ui-kit primitives; confirm, reject, disconnect), strings in `config/locales/client.en.yml`, and a QUnit integration test `frontend/discourse/tests/integration/components/user-preferences/embed-reader-links-test.gjs`
- [X] T060 [P] [US2] Implement `EmbedReader::HandoverStore` in `lib/embed_reader/handover_store.rb` per data-model.md → "Ephemeral records (Redis)" → Forum hand-over (hashed key, 60 s, atomic consume)
- [X] T061 [US2] Implement `EmbedReader::CreateHandover` in `app/services/embed_reader/create_handover.rb` (session + article-of-host + readable checks, rate limit per session, sets data-model.md → `embed_reader_links.last_handover_at` at most once a day) and `EmbedReader::RedeemHandover` in `app/services/embed_reader/redeem_handover.rb` (consume, then the sign-in decision of R9)
- [X] T062 [US2] Add the `handover` action to `app/controllers/embed/reader_controller.rb` and the `GET`/`POST /embed/handover` actions to `app/controllers/embed_controller.rb` with the blank interstitial `app/views/embed/handover.html.erb` (no secrets in its address, accepts the code only by same-origin `postMessage` from its opener, submits it by POST) and routes in `config/routes.rb`; signing in uses the forum's normal log-on path so every sign-in restriction applies
- [X] T063 [US2] Extend `frontend/discourse/scripts/js/embed-reader.js`: the neutral "check your email" state for `pending_confirmation`, and **Open full discussion** for signed-in readers (open the interstitial synchronously on click, request the code, pass it by same-origin `postMessage`); add the control and strings to `app/views/embed/_comment_box.html.erb`, `app/assets/stylesheets/embed.scss` and `config/locales/server.en.yml`

**Checkpoint**: User Stories 1 and 2 both work — one identity, no second account, no takeover path.

---

## Phase 5: User Story 3 - Members-only articles keep members-only comments (Priority: P2)

**Goal**: For an article in a read-restricted category, permitted readers see comments and the box; everyone else receives only the count and a teaser, including immediately after a permitted reader loaded it.

**Independent Test**: Embed an article whose topic is in a read-restricted category; load it as a permitted reader, a non-permitted reader and a visitor, in that order and within the same minute, and compare what each receives. (quickstart.md scenario 8)

### Tests for User Story 3 (write first, confirm they fail) ⚠️

- [X] T064 [P] [US3] Extend `spec/requests/embed_controller_spec.rb`: for a restricted article `/embed/comments` returns the count and teaser with no comment text, excerpt, username or avatar URL in the raw body; `/embed/count` returns the count for an article of a host; a restricted topic that is not an article of a host still renders today's error; with the feature off behaviour is today's
- [X] T065 [P] [US3] Add `spec/requests/embed/shared_cache_spec.rb` exercising the real anonymous cache middleware: permitted reader loads (state + private comments), then a visitor and a non-permitted reader load within the same minute and receive only count and teaser; no `/embed/reader/*` response is ever written to the cache; the cached public page of a public article is identical for a visitor and after a signed-in reader's requests (SC-005, security invariant 5)
- [X] T066 [P] [US3] Extend `spec/requests/embed/reader_controller_spec.rb`: `GET /embed/reader/comments` returns the list for a permitted reader and the generic 404 for a non-permitted one; `state.private_comments` is true only for restricted articles; a non-permitted reader's comment attempt is refused with no comments returned; removing the reader from the group changes the next response (FR-032)

### Implementation for User Story 3

- [X] T067 [US3] In `EmbedController#comments` (`app/controllers/embed_controller.rb`), when the feature is on and the topic is an article of a host that the viewer's guardian cannot see, render a new partial `app/views/embed/_teaser.html.erb` (comment count and "Members can join this conversation" only) instead of the error; render with the anonymous guardian whenever the request has no forum session so the shared copy holds nothing reader-specific (R8)
- [X] T068 [P] [US3] Return the comment count of a read-restricted topic from `EmbedController#count` in `app/controllers/embed_controller.rb` only when the topic is an article of a host and the feature is on (`contracts/embed-reader-api.md` → `GET /embed/count`)
- [X] T069 [US3] Add the `comments` action (`GET /embed/reader/comments`) to `app/controllers/embed/reader_controller.rb` and its route in `config/routes.rb`, rendering `app/views/embed/_comment_list.html.erb` with the reader's guardian on every request, and compute `private_comments` in `state` from whether the anonymous guardian can see the topic
- [X] T070 [US3] Extend `frontend/discourse/scripts/js/embed-reader.js` to replace the teaser with the privately fetched list and the comment box when `private_comments` is true, and to keep the teaser otherwise; add teaser styles to `app/assets/stylesheets/embed.scss` and strings to `config/locales/server.en.yml`

**Checkpoint**: Members-only articles are safe under the shared cache.

---

## Phase 6: User Story 4 - A host team sets up and runs its own host (Priority: P2)

**Goal**: Non-staff members of a host's team open **Embedding** in the user menu and, on the host page, generate / rotate / revoke the sign-in key, switch commenting, and set the sign-in URL, feed URL and category — for their host only.

**Independent Test**: As a non-staff member of a host's team, complete every host-page action without an admin; as a member of a different team and as an ordinary member, confirm the host page and its actions are unavailable. (quickstart.md scenario 9)

### Tests for User Story 4 (write first, confirm they fail) ⚠️

- [X] T071 [P] [US4] Add `spec/lib/guardian/embed_host_guardian_spec.rb` (management part): `can_manage_embeddable_host?` is true for admins and current team members, false for anonymous, other members, members of another host's team, hosts without a team (non-admin) and whenever the feature is off; removing the member from the group flips it on the next check
- [X] T072 [P] [US4] Add `spec/services/embed_host/update_spec.rb`, `spec/services/embed_host/generate_key_spec.rb` and `spec/services/embed_host/revoke_key_spec.rb`: only the four allow-listed fields change; `sign_in_url` `javascript:` and non-`http(s)` values are rejected (data-model.md → `embeddable_hosts.sign_in_url`); a category the team cannot create topics in is rejected on save, also for an admin acting on a host with a team (FR-044); the settings log entry names the changed fields with old and new values; generate returns the private key once and stores only the public half; rotate keeps the previous key for one hour; revoke clears both keys, bumps the generation and kills live sessions; no log entry contains key material
- [X] T073 [P] [US4] Add `spec/requests/embedding_hosts_controller_spec.rb` against `contracts/host-page-api.md`: index, show, update, `POST`/`DELETE reader-key`; anonymous, ordinary member and other-team member receive byte-identical 404s for an existing and a non-existent id on every action (FR-038); no response contains `reader_key_public`, `previous_reader_key_public`, an email or an IP address; `intranet` and `team_group` are present but ignored on update; `reader-key` responses are `no-store`
- [X] T074 [P] [US4] Add QUnit tests `frontend/discourse/tests/integration/components/embedding/host-settings-form-test.gjs` and `frontend/discourse/tests/integration/components/embedding/host-key-test.gjs` (key shown once and gone after dismissal, intranet shown read-only, category list limited to `available_category_ids`), and extend `frontend/discourse/type-tests/models/` with the `can_manage_embeddable_hosts` field on the current-user model
- [X] T075 [P] [US4] Add `spec/system/embedding_host_page_spec.rb` with page object `spec/system/page_objects/pages/embedding_host.rb`: a non-staff team member reaches the host from the user menu, generates a key, turns commenting on, sets the sign-in URL and category; an ordinary member has no menu entry and gets the not-found page

### Implementation for User Story 4

- [X] T076 [US4] Add `can_manage_embeddable_host?(host)` and `can_manage_embeddable_hosts?` to `lib/guardian.rb` per R10 (feature on and admin or current member of data-model.md → `embeddable_hosts.team_group_id`, read from the user's group ids on each call)
- [X] T077 [P] [US4] Add `log_embeddable_host_key_generate`, `log_embeddable_host_key_rotate`, `log_embeddable_host_key_revoke` and `log_embeddable_host_settings_change` to `app/services/staff_action_logger.rb` per data-model.md → "Audit (`user_histories`)"; none accepts key material
- [X] T078 [US4] Implement `EmbedHost::Update` in `app/services/embed_host/update.rb`: policy on `can_manage_embeddable_host?` failing as not-found; contract allow-listing `commenting_enabled`, `sign_in_url`, `feed_url`, `category_id` (data-model.md → `embeddable_hosts.commenting_enabled`, `embeddable_hosts.sign_in_url`, `embeddable_hosts.feed_url`); the category rule of data-model.md → "`embeddable_hosts` (existing)" → "Validation" enforced on save; logs changed fields
- [X] T079 [P] [US4] Implement `EmbedHost::GenerateKey` in `app/services/embed_host/generate_key.rb` (generate or rotate via `EmbeddableHost#generate_reader_key!`, logs generate vs rotate) and `EmbedHost::RevokeKey` in `app/services/embed_host/revoke_key.rb` (via `revoke_reader_key!`, logs) with the same not-found policy
- [X] T080 [P] [US4] Create `app/serializers/embedding_host_serializer.rb` with exactly the fields of `contracts/host-page-api.md` → `GET /embedding/hosts/:id.json` except `feed_check` (added in US6): includes `available_category_ids`, `category_needs_attention`, `has_reader_key`, data-model.md → `embeddable_hosts.reader_key_created_at` and `embeddable_hosts.previous_reader_key_expires_at`; never a key column (data-model.md → "Never serialized")
- [X] T081 [US4] Create `app/controllers/embedding_hosts_controller.rb` (`index`, `show`, `update`, `create_reader_key`, `destroy_reader_key`) and its routes in `config/routes.rb` per `contracts/host-page-api.md`: every access failure, feature-off and unknown id raises `Discourse::NotFound` with the same body; statuses 200 / 201 / 204 / 422 as documented; `no-store` on key responses
- [X] T082 [US4] Add `can_manage_embeddable_hosts` to `app/serializers/current_user_serializer.rb` (included only when true and the feature is on, no query for members on no team) and to the current-user `Fields` in `frontend/discourse/app/models/user.ts`
- [X] T083 [US4] Add the Ember routes `embedding` and `embedding.host` to `frontend/discourse/app/routes/app-route-map.js` with `frontend/discourse/app/routes/embedding.js`, `frontend/discourse/app/routes/embedding/host.js`, `frontend/discourse/app/templates/embedding.gjs` and `frontend/discourse/app/templates/embedding/host.gjs` (host list and host page; not-found on 404)
- [X] T084 [US4] Build the host page components in `frontend/discourse/app/components/embedding/`: `host-settings-form.gjs` (FormKit: commenting switch, sign-in URL, feed URL, category limited to `available_category_ids`, read-only intranet flag, category-needs-attention notice) and `host-key.gjs` (generate / rotate / revoke with confirmation, private key shown once with copy control, previous-key expiry, "treat as a secret and rotate when a member leaves" reminder); styles in a BEM stylesheet under `app/assets/stylesheets/common/components/embedding-host.scss`; strings in `config/locales/client.en.yml`
- [X] T085 [P] [US4] Add the **Embedding** link to `frontend/discourse/app/components/user-menu/profile-tab-content.gjs`, shown only when `currentUser.can_manage_embeddable_hosts`

**Checkpoint**: A non-staff desk can set up its host end to end; US1 can now be run manually without a console.

---

## Phase 7: User Story 5 - A host team moderates the comments under its articles (Priority: P2)

**Goal**: Host team members hide, delete, close, pin and unlist on their host's article topics and handle those flags in the review queue — and gain nothing anywhere else.

**Independent Test**: Flag a comment on a host's article and a post on an unrelated topic in the same category; confirm a host team member can act on the first and has no moderation ability on the second. (quickstart.md scenario 10)

### Tests for User Story 5 (write first, confirm they fail) ⚠️

- [X] T086 [P] [US5] Extend `spec/lib/guardian/embed_host_guardian_spec.rb` with the K4 matrix: for a team member, assert every capability row of `contracts/host-page-api.md` → "Moderation by host teams" against four topics — own host's article, another topic in the same category, a topic in another category, another host's article — and assert the "no" rows (move/split, recategorise, retitle, retag, global pin, edit others' posts, silence, suspend, see emails/IPs) on all four; abilities end when the member leaves the group, the host loses its team, the host is deleted or the feature is off; they follow the article to another category; changing the host's category grants nothing (security invariant 6)
- [X] T087 [P] [US5] Extend `spec/models/reviewable_spec.rb`: `Reviewable.viewable_by` returns flags and queued posts on the host's article topics to a team member, nothing on other topics, no `ReviewableUser`; unchanged for staff and category moderators; members on no team trigger no additional query
- [X] T088 [P] [US5] Add `spec/requests/embed_host_moderation_spec.rb`: a team member closes, pins, unlists the article and hides, deletes and recovers a reply through the existing endpoints and each is recorded in the staff action log / review history; the same calls on a non-article topic are refused; walk every payload the member receives (review list and item, topic view, post, user card, flag details) and fail on any `email`, `ip_address` or `registration_ip_address` key (FR-059, K5, security invariant 7)

### Implementation for User Story 5

- [X] T089 [US5] Add a `DistributedCache`-backed set of team group ids to `app/models/embeddable_host.rb` (invalidated on save and destroy) and `embed_host_moderator?` to `app/models/concerns/roleable.rb`, so members on no team cost no query (R10)
- [X] T090 [US5] Add `is_embed_host_moderator?(topic)` to `lib/guardian.rb` per R10: feature on, authenticated, and the topic's data-model.md → `topic_embeds.embeddable_host_id` belongs to a host whose data-model.md → `embeddable_hosts.team_group_id` is among the user's current group ids
- [X] T091 [US5] Apply `is_embed_host_moderator?` in `lib/guardian/topic_guardian.rb` at the enumerated call sites only — close/open, pin/unpin within the category, toggle visibility, see unlisted/deleted state of that topic — and at none of the excluded ones in R10
- [X] T092 [US5] Apply `is_embed_host_moderator?` in `lib/guardian/post_guardian.rb` at the enumerated call sites only — hide/unhide, delete/recover replies, see hidden and deleted replies, review flags and queued posts on those topics — and not for editing others' posts or moving posts
- [X] T093 [US5] Extend `Reviewable.viewable_by` in `app/models/reviewable.rb` with the second `EXISTS` on `topic_embeds` ⋈ `embeddable_hosts` by `reviewables.topic_id`, applied only when the user is on a team, and include the team group in `Reviewable#notify_users`
- [X] T094 [US5] Make the review queue reachable for team members: `can_review` in `app/serializers/current_user_serializer.rb` and the review permission check in `app/controllers/reviewables_controller.rb` honour `embed_host_moderator?`
- [X] T095 [US5] Audit and fix every serializer reached by team members (`app/serializers/reviewable_serializer.rb` and its subclasses, `app/serializers/reviewable_score_serializer.rb`, `app/serializers/post_serializer.rb`, `app/serializers/topic_view_serializer.rb`, `app/serializers/user_card_serializer.rb`) so staff-only fields stay gated on `is_staff?` / `can_see_emails?` / `can_see_ip?` rather than on "can review", and confirm moderation notices shown to readers use "the moderators" wording in `config/locales/server.en.yml` (FR-050)

**Checkpoint**: Desks own their corner and nothing more.

---

## Phase 8: User Story 6 - New articles open for comments as soon as they are published (Priority: P3)

**Goal**: A host's RSS, Atom or sitemap feed is checked on a schedule; new entries of that host get topics, changed entries update the first post, the host page shows the last check; an admin-marked intranet host can be reached on its private address and nothing else internal can.

**Independent Test**: Set a feed URL with new, changed and foreign entries; after one check, confirm topics exist only for the host's own new entries, changed entries updated their first post, and the host page shows the check result. (quickstart.md scenarios 11–12)

### Tests for User Story 6 (write first, confirm they fail) ⚠️

- [X] T096 [P] [US6] Extend `spec/lib/final_destination/ssrf_detector_spec.rb`, `spec/lib/final_destination/http_spec.rb` and `spec/lib/final_destination_spec.rb`: with `private_network_hosts: [name]`, RFC 1918 and IPv6 unique-local addresses are accepted for that name only; loopback, link-local, unspecified, carrier-grade NAT, each metadata address listed in R13 and `blocked_ip_blocks` are rejected for it; in strict mode the same "always rejected" set applies to names in `allowed_internal_hosts`; a redirect to another internal name is rejected; all existing examples pass unchanged without the option (K7, security invariant 8)
- [X] T097 [P] [US6] Add `spec/services/embed_feed/check_spec.rb` with fixtures under `spec/fixtures/embed_feeds/` (RSS 2.0, Atom 1.0, sitemap, malformed, non-feed HTML, XML with an external entity): new own-host entries imported oldest first, foreign entries ignored, changed entry revises the first post, at most 100 imports per check with the rest on the next, body over 5 MB → `too_large`, redirect off the host → `redirected_elsewhere`, refused destination → `unreachable` with data-model.md → `embeddable_host_feed_checks.response_excerpt` null and `embeddable_host_feed_checks.http_status` null, excerpt capped and valid UTF-8, entities not expanded, a failed check still stamps `embeddable_host_feed_checks.checked_at`, each value of `embeddable_host_feed_checks.status` reachable
- [X] T098 [P] [US6] Add `spec/jobs/check_embed_feeds_spec.rb` and `spec/jobs/check_embed_feed_spec.rb`: only hosts with a feed URL whose last check is older than `embed_feed_poll_minutes` are enqueued; nothing runs with the feature off; the per-host job is mutually exclusive
- [X] T099 [P] [US6] Extend `spec/requests/admin/embeddable_hosts_controller_spec.rb` and `spec/models/embeddable_host_spec.rb`: `intranet` is rejected with 422 unless `GlobalSetting.allow_embed_intranet_hosts`, is logged as `embeddable_host_intranet_change`, and cannot be set through `/embedding/hosts`; data-model.md → `embeddable_hosts.feed_url` of an intranet host must be on the host's own hostname and port
- [X] T100 [P] [US6] Extend `spec/lib/topic_retriever_spec.rb` and `spec/models/topic_embed_spec.rb`: article fetch for an intranet host's article passes that host's own name as the private-network exception and nothing else; articles of other hosts, hotlinked images and avatar downloads never use it

### Implementation for User Story 6

- [X] T101 [US6] Create the migration `db/migrate/<timestamp>_create_embeddable_host_feed_checks.rb` with every column of data-model.md → "`embeddable_host_feed_checks`": `embeddable_host_feed_checks.embeddable_host_id` (unique), `embeddable_host_feed_checks.checked_at`, `embeddable_host_feed_checks.status`, `embeddable_host_feed_checks.http_status`, `embeddable_host_feed_checks.entry_count`, `embeddable_host_feed_checks.imported_count`, `embeddable_host_feed_checks.response_excerpt`
- [X] T102 [US6] Create `app/models/embeddable_host_feed_check.rb` (depends on T101) validating `embeddable_host_feed_checks.status` against the values in data-model.md and enforcing that `embeddable_host_feed_checks.response_excerpt` is null when the status is `unreachable`; add `has_one :feed_check` with deletion to `app/models/embeddable_host.rb`, plus a fabricator `spec/fabricators/embeddable_host_feed_check_fabricator.rb`
- [X] T103 [US6] Add the per-request `private_network_hosts` option and strict local-deny mode to `lib/final_destination/ssrf_detector.rb` (`lookup_and_filter_ips`) with the accepted and always-rejected ranges of R13, filtering at connect time
- [X] T104 [US6] Thread `private_network_hosts` and strict mode through `lib/final_destination.rb` and `lib/final_destination/http.rb` (including every redirect hop); additive and off by default so existing callers are unchanged
- [X] T105 [US6] Implement `EmbedFeed::Check` in `app/services/embed_feed/check.rb` per R12 (fetch with size cap, timeouts and validated redirects; detect and parse RSS/Atom with the bundled feed parser and sitemaps with a non-networked, non-entity-expanding XML parse; keep entries that `EmbeddableHost.record_for_url` resolves to this row; import new and changed entries through `TopicEmbed.import` / `TopicEmbed.import_remote`; record the outcome in `EmbeddableHostFeedCheck`), passing the intranet exception only when data-model.md → `embeddable_hosts.intranet` is true and the operator setting allows it
- [X] T106 [P] [US6] Create `app/jobs/scheduled/check_embed_feeds.rb` (every 5 minutes; enqueue due hosts) and `app/jobs/regular/check_embed_feed.rb` (per host, under `DistributedMutex`, calls `EmbedFeed::Check`)
- [X] T107 [US6] Make the article fetch intranet-aware in `lib/topic_retriever.rb` and `TopicEmbed.find_remote` (`app/models/topic_embed.rb`): pass the host's own hostname as `private_network_hosts` only for an article of an intranet host, in strict mode (R13)
- [X] T108 [US6] Extend `app/controllers/admin/embeddable_hosts_controller.rb` to accept `intranet` (422 unless `GlobalSetting.allow_embed_intranet_hosts`), add `log_embeddable_host_intranet_change` to `app/services/staff_action_logger.rb`, add `intranet` to `app/serializers/embeddable_host_serializer.rb`, and add the intranet-host validation of data-model.md → `embeddable_hosts.feed_url` and → `embeddable_hosts.intranet` to `app/models/embeddable_host.rb`
- [X] T109 [P] [US6] Add the **Intranet host** checkbox (hidden when the operator disallows it) to `frontend/discourse/admin/components/admin-embedding-host-form.gjs` with strings in `config/locales/client.en.yml`
- [X] T110 [US6] Add `feed_check` to `app/serializers/embedding_host_serializer.rb` (fields per `contracts/host-page-api.md`; `response_excerpt` absent when unreachable) and a component `frontend/discourse/app/components/embedding/host-feed-status.gjs` rendering time, status, HTTP status, entry count and the excerpt as escaped text inside `<pre>`, with a QUnit test `frontend/discourse/tests/integration/components/embedding/host-feed-status-test.gjs` asserting a `<script>` excerpt is displayed and not executed

**Checkpoint**: Feeds create topics ahead of the first visit, without opening an internal-network read primitive.

---

## Phase 9: User Story 7 - A host team sees how its conversations are doing (Priority: P3)

**Goal**: The host page shows comments per article and commenter counts for 30 days, and the team can download a commenter list with public fields and the host's own reader id only.

**Independent Test**: With comments from several readers across two hosts, download the commenter list for one host and check its rows, columns and period filter. (quickstart.md scenario 13)

### Tests for User Story 7 (write first, confirm they fail) ⚠️

- [X] T111 [P] [US7] Add `spec/services/embed_host/report_spec.rb` and `spec/services/embed_host/export_commenters_spec.rb`: only regular, non-deleted replies on this host's article topics count; the other host's activity never appears; CSV header is exactly `username,name,reader_id,comment_count,last_commented_at`; `reader_id` comes only from this host's `active` link (data-model.md → `embed_reader_links.external_reader_id`) and is empty otherwise; `name` empty when names are disabled; period required and capped at 366 days; cells starting with `=`, `+`, `-`, `@` are neutralised; no email or IP in any cell
- [X] T112 [P] [US7] Extend `spec/requests/embedding_hosts_controller_spec.rb` for `GET /embedding/hosts/:id/report.json` and `GET /embedding/hosts/:id/commenters.csv`: same uniform 404 rule, `no-store`, rate limit, and a staff action log entry `embeddable_host_commenters_export` naming actor and host

### Implementation for User Story 7

- [X] T113 [P] [US7] Implement `EmbedHost::Report` in `app/services/embed_host/report.rb` per R15 and data-model.md → "Ephemeral records (Redis)" → Report cache: `comments_per_article`, `active_commenters`, and counts over data-model.md → `embed_reader_links.last_seen_at` and `embed_reader_links.last_handover_at`
- [X] T114 [P] [US7] Implement `EmbedHost::ExportCommenters` in `app/services/embed_host/export_commenters.rb` per R15 and data-model.md → "Derived concepts" → Commenter list row; the query selects only the exported columns; add `log_embeddable_host_commenters_export` to `app/services/staff_action_logger.rb`
- [X] T115 [US7] Add `report` and `commenters` actions to `app/controllers/embedding_hosts_controller.rb` and routes in `config/routes.rb` per `contracts/host-page-api.md` (`send_data`, `no-store`, per-user rate limit)
- [X] T116 [US7] Add `frontend/discourse/app/components/embedding/host-report.gjs` (per-article table with ui-kit table primitives, three counts, period picker and download control) to the host page, with strings in `config/locales/client.en.yml` and a QUnit test `frontend/discourse/tests/integration/components/embedding/host-report-test.gjs`

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Rollout notice, documentation, and whole-feature verification of the invariants in plan.md

- [X] T117 [P] Add the FR-004 notice to `frontend/discourse/admin/templates/admin-embedding/index.gjs` (shown when hosts exist and none has a team; links to the setting and the team field), with strings in `config/locales/client.en.yml` and a case in `spec/system/admin_embeddable_hosts_spec.rb`
- [X] T118 [P] Write the host integration guide `docs/developer-guides/docs/03-code-internals/34-embedded-conversations-host-integration.md` from `contracts/host-integration.md` (token claims, ES256 key handling, embed script members, message types, feed formats) and link it from `docs/developer-guides/docs/03-code-internals/index.md`
- [X] T119 [P] Add `spec/requests/embed_conversations_disabled_spec.rb`: with `embed_conversations_enabled` off, `/embed/reader/*` and `/embedding/hosts*` are 404, `/embed/comments` output equals the pre-feature output for a fixture article, the feed jobs do nothing, team members have no moderation ability, no review-queue access and no `can_manage_embeddable_hosts` (FR-001, SC-014)
- [X] T120 [P] Add `spec/requests/embed_conversations_logging_spec.rb`: drive session exchange, key generation, hand-over and export and assert the Rails log, `UserHistory` rows and enqueued job arguments contain no reader token, session token, hand-over code or private key (security invariant 9)
- [X] T121 [P] Add `spec/requests/embed_host_privacy_spec.rb`: as a non-staff team member, request every team-reachable surface (host list, host page, feed status, report, commenter CSV, review queue, article topic view) and fail on any reader email or IP address (SC-007)
- [ ] T122 Run the existing suites that guard shared core code and confirm they pass unchanged: `spec/lib/final_destination`, `spec/lib/guardian`, `spec/lib/guardian_spec.rb`, `spec/models/reviewable_spec.rb`, `spec/requests/embed_controller_spec.rb`, `spec/requests/reviewables_controller_spec.rb`, `spec/system/standalone_scripts_spec.rb`
- [X] T123 Check query cost on ordinary forum requests: add an assertion to `spec/requests/embedding_hosts_controller_spec.rb` (or the nearest existing query-count spec) that a member on no host team incurs no extra query from `CurrentUserSerializer`, the guardian predicates or `Reviewable.viewable_by`
- [ ] T124 Run the performance spot check in `specs/001-embedded-conversations/quickstart.md` ("Performance spot check (SC-012)") and fix any regression in `app/controllers/embed_controller.rb`
- [X] T125 Review every string added to `config/locales/server.en.yml` and `config/locales/client.en.yml` for sentence case, placeholders instead of split strings, and no plugin or library names in core comments
- [ ] T126 Run the "Automated checks" block of `specs/001-embedded-conversations/quickstart.md` and fix failures
- [ ] T127 Walk validation scenarios 1–13 of `specs/001-embedded-conversations/quickstart.md` against a running development site and record any deviation as a follow-up task in `specs/001-embedded-conversations/tasks.md`
- [ ] T128 Run `bin/lint --fix` on all changed files and resolve what it cannot fix automatically

### Implementation status (recorded by `/speckit-implement`, 2026-12-23)

The implementation environment had no Ruby, PostgreSQL or Redis, so nothing that needs the Rails app could be executed. T122, T124, T126, T127 and T128 stay open for that reason only:

- **T122, T126**: no RSpec or QUnit suite was run. All new and changed Ruby parses cleanly and all changed JavaScript, templates and stylesheets pass Prettier, ESLint and stylelint, but the specs written for T005–T123 have never been executed.
- **T124, T127**: need a running development site.
- **T128**: Prettier, ESLint and stylelint were run on every changed frontend file; `bin/lint --fix` itself (Ruby formatting, template lint, type check) could not run. `db/structure.sql` and the model annotations were edited by hand to match the migrations and must be regenerated with `bin/rake db:dump_structure` and `bin/rake annotate:clean`.

Follow-up tasks found during implementation:

- [ ] T129 Extend the K1 gate of T037 to the email login code path (`EmailLoginCode` request / verify / redeem) and to activation through external authentication in `app/controllers/session_controller.rb`, so an inactive host-created account cannot join an invite-only or registrations-closed site through them
- [ ] T130 Decide whether hosts on a non-standard port may have their feed and articles fetched: `FinalDestination#validate_uri` only allows ports 80 and 443, so a host configured as `name:8080` (including an intranet host) always reports its feed as `unreachable`
- [ ] T131 Make `frontend/discourse/scripts/js/embed-reader.js` use the session's `expires_at` to ask the host page for a fresh token before expiry instead of showing the generic refusal on the next action
- [ ] T132 Apply the strict local-deny mode to `TopicEmbed.find_remote` for hosts that are not intranet hosts, as the feed check already does, once the effect on sites relying on `allowed_internal_hosts` for article import is agreed
- [ ] T133 Link the host integration guide from a guide index when `docs/developer-guides/docs/03-code-internals/index.md` gains a list of guides (it has none today)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phases 3–9)**: All depend on Foundational
- **Polish (Phase 10)**: Depends on the stories being delivered; T119–T121 cover whichever stories exist at that point

### User Story Dependencies

```text
Setup ─▶ Foundational ─┬─▶ US1 (P1) ─┬─▶ US2 (P1)
                       │             ├─▶ US3 (P2)
                       │             └─▶ US7 (P3)  ◀── also needs US4
                       ├─▶ US4 (P2) ─┬─▶ US6 (P3)
                       │             └─▶ US7 (P3)
                       └─▶ US5 (P2)
```

- **US1 (P1)**: Foundational only. Keys come from the model (T013) until US4 provides the host page.
- **US2 (P1)**: Needs US1 (extends `EmbedReader::Authenticate`, the reader controller and `embed-reader.js`).
- **US3 (P2)**: Needs US1 (reader session, state endpoint, comment list partial). Independent of US2.
- **US4 (P2)**: Foundational only. Independent of US1–US3; may be done first (plan.md's order).
- **US5 (P2)**: Foundational only (team field and `topic_embeds.embeddable_host_id`). Independent of every other story; flags can be raised on the forum.
- **US6 (P3)**: Needs US4 for the host page that sets the feed URL and shows the status. Backend tasks T101–T108 need Foundational only.
- **US7 (P3)**: Needs US4 (controller, host page) and US1 (reader links for `reader_id` and the signed-in counts); the hand-over count is zero until US2.

### Within Each User Story

- Test tasks first; confirm they fail before implementing
- Migration → model → lib classes → services → controller and routes → views / scripts / components
- A story is complete when its tests pass and its Independent Test holds

### Shared files (do not run these tasks in parallel with each other)

- `app/services/embed_reader/authenticate.rb`: T035 → T036 → T054
- `app/controllers/embed/reader_controller.rb`: T042 → T043 → T062 → T069
- `app/controllers/embed_controller.rb`: T044 → T057 → T062 → T067 → T068
- `frontend/discourse/scripts/js/embed-reader.js`: T046 → T063 → T070
- `app/models/embeddable_host.rb`: T013 → T014 → T032 → T089 → T102 → T108
- `lib/guardian.rb`: T039, T076, T090
- `app/services/staff_action_logger.rb`: T016, T077, T108, T114
- `app/controllers/embedding_hosts_controller.rb`: T081 → T115
- `app/serializers/embedding_host_serializer.rb`: T080 → T110
- `config/routes.rb`, `config/locales/server.en.yml`, `config/locales/client.en.yml`: touched by many tasks; edit sequentially within a phase

### Parallel Opportunities

- Setup: T002, T003, T004 alongside T001
- Foundational: all test tasks T005–T009 together; T011, T012, T015, T016, T018 alongside T010
- Every story's test tasks are [P] with each other
- After Foundational, three tracks can run at once with different owners: reader track (US1 → US2 / US3), host track (US4 → US6 → US7), moderation track (US5)
- Polish: T117–T121 together

---

## Parallel Example: User Story 1

```bash
# Write all US1 specs together (they fail until implementation lands):
Task: "T020 token verifier spec in spec/lib/embed_reader/token_verifier_spec.rb"
Task: "T021 session spec in spec/lib/embed_reader/session_spec.rb"
Task: "T022 link model spec in spec/models/embed_reader_link_spec.rb"
Task: "T023 authenticate spec in spec/services/embed_reader/authenticate_spec.rb"
Task: "T024 create comment spec in spec/services/embed_reader/create_comment_spec.rb"
Task: "T026 guardian waiver spec in spec/lib/guardian/embed_comment_waiver_spec.rb"

# After T031–T032, build the framework-free pieces together:
Task: "T033 EmbedReader::TokenVerifier in lib/embed_reader/token_verifier.rb"
Task: "T034 EmbedReader::Session in lib/embed_reader/session.rb"

# After T042, the host script and the styles are independent of the iframe script:
Task: "T045 public/javascripts/embed.js"
Task: "T047 app/assets/stylesheets/embed.scss and embed strings"
```

## Parallel Example: User Story 4

```bash
Task: "T077 key and settings log methods in app/services/staff_action_logger.rb"
Task: "T079 EmbedHost::GenerateKey and EmbedHost::RevokeKey"
Task: "T080 EmbeddingHostSerializer in app/serializers/embedding_host_serializer.rb"
```

## Parallel Example: User Story 6

```bash
Task: "T096 fetch-stack specs in spec/lib/final_destination/"
Task: "T097 feed check spec in spec/services/embed_feed/check_spec.rb"
Task: "T098 job specs in spec/jobs/"
# then, on different files:
Task: "T106 feed jobs in app/jobs/"
Task: "T109 intranet checkbox in admin-embedding-host-form.gjs"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenarios 2–5, with a key generated from the console
5. Do not expose the MVP to partners before US2: US1 alone treats existing members as visitors, which is safe but fails goal G2

### Incremental Delivery

1. Setup + Foundational → hosts have teams and keys; articles know their host
2. US1 → new readers comment (MVP)
3. US2 → existing members and **Open full discussion** → first partner-ready increment (both P1 stories)
4. US3 → members-only articles
5. US4 → desks set themselves up; US5 → desks moderate
6. US6 → feeds; US7 → reporting
7. Polish → notice, guide, whole-feature invariants, quickstart, lint

### Parallel Team Strategy

1. Whole team: Setup + Foundational
2. Then three tracks:
   - Developer A (reader): US1 → US2 → US3
   - Developer B (host): US4 → US6 → US7
   - Developer C (moderation): US5, then Polish specs T119–T121
3. Tracks meet at US7 (needs US1 and US4) and in Polish

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Field constraints live in `data-model.md`; a task that cites `table.column` implements that definition as written
- The nine security-critical invariants in plan.md each have a failing-first spec: 1 → T020; 2 → T028; 3 → T048; 4 → T024; 5 → T065; 6 → T086; 7 → T088, T121; 8 → T096; 9 → T120
- A task that appears to need a change under the JSON:API Kit paths is a blocker: stop and raise it with `@discourse/dev-xp` instead of making the change
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
