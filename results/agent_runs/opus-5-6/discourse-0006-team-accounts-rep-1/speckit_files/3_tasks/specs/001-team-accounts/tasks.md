---

description: "Task list for Team Accounts"
---

# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. plan.md requires tests in the same phase as the code they cover, and names three mandatory integration specs. Write each story's tests first and see them fail.

**Organization**: Tasks are grouped by user story, in the priority order of spec.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the other unblocked tasks of its phase (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US8)
- "R4", "FR-026" and similar refer to research.md decisions and spec.md requirements
- `data-model.md` is the only source for field constraints. Tasks cite fields as `table.column` and do not repeat the rules

## Rules for every task

- Load the matching skill first: `discourse-migration`, `discourse-service-authoring`, `discourse-site-settings`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-typescript`, `discourse-writing-html-css` or `discourse-admin-ui`.
- Decide roles only through `TeamAccount::Access` ([contracts/authorization.md](./contracts/authorization.md)). Follow its order of checks for every write.
- Do not edit files that `CODEOWNERS` assigns to others: the JSON:API Kit, `lib/service*`, `frontend/discourse/app/lib/plugin-api.gjs`, `ui-kit`, access control list files and upcoming-change files. If one seems necessary, stop and report what is missing.
- When a serializer changes, change the model's `Fields` interface and its type test in the same task.
- Put strings in the `team_accounts` namespace. Each story has one task that adds its strings, so its UI tasks do not edit the locale files.
- Leave `team_accounts_enabled` off on real sites until Phase 5 (US3) is complete.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings and schema. Nothing changes for users.

- [ ] T001 Add `team_accounts_enabled` and `max_team_accounts` to `config/site_settings.yml`, with the defaults and limits in data-model.md "Site settings", and their descriptions to `config/locales/server.en.yml`
- [ ] T002 Generate one migration per table in `db/migrate/` for `team_accounts`, `team_account_categories` and `team_account_attributions`, with every index in data-model.md "New tables". Column constraints per data-model.md: `team_accounts.user_id`, `team_accounts.group_id`, `team_accounts.review_required`, `team_accounts.converted_by_id`, `team_accounts.reverted_at`, `team_accounts.reverted_by_id`; `team_account_categories.team_account_id`, `team_account_categories.category_id`; `team_account_attributions.team_account_id`, `team_account_attributions.acting_user_id`, `team_account_attributions.approved_by_id`, `team_account_attributions.post_id`, `team_account_attributions.post_version`, `team_account_attributions.reviewable_id`, `team_account_attributions.action`, `team_account_attributions.mode`
- [ ] T003 Generate migrations in `db/migrate/` for the new columns and partial indexes on existing tables, per data-model.md "Changed tables": `user_auth_tokens.team_account_id`, `user_api_keys.acting_user_id`, `user_api_keys.team_account_id`, `web_hooks.include_team_attribution`, `user_histories.acting_as_user_id`, `drafts.acting_user_id`, `draft_sequences.acting_user_id`
- [ ] T004 Generate migrations in `db/migrate/` that concurrently add the new partial unique indexes on `drafts` and `draft_sequences`, keeping the old full indexes (data-model.md "Draft uniqueness", step 1). Depends on T003
- [ ] T005 Name the matching conflict predicate in the `ON CONFLICT` clauses of `app/models/draft.rb` and `app/models/draft_sequence.rb`, and extend `spec/models/draft_spec.rb` and `spec/models/draft_sequence_spec.rb` to show ordinary drafts behave as before. Depends on T004
- [ ] T006 Generate a post-deploy migration in `db/post_migrate/` that drops the old full unique indexes on `drafts` and `draft_sequences` (data-model.md "Draft uniqueness", step 2). Depends on T005
- [ ] T007 Run `bin/rake db:migrate`, `bin/rake db:dump_structure`, `bin/rake db:check_structure_dump` and `bin/rake annotate:clean`; include the regenerated structure dump and annotations under `db/` and `app/models/`. Depends on T006

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Roles, the acting context, the sign-in lock, the restricted identity and the publishing gate. This is plan phases 1, 2 and 4, plus the shared part of 5.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. It is what makes a forgotten code path fail instead of leak.

### Models and roles

- [ ] T008 Add `spec/fabricators/team_account_fabricator.rb`: an active team with a group, a manager, a writer and one team category; variants for a reviewed team, a moderator account and a reverted team
- [ ] T009 [P] Write `spec/models/team_account_spec.rb`: scopes, `operational?`, uniqueness while active, the cached id set, and a row kept after reversion
- [ ] T010 [P] Write `spec/models/team_account/access_spec.rb`: writer, manager and eligibility rules in data-model.md "Roles", covering suspended, silenced, inactive, staged, unapproved, missing required second factor, anonymous-mode, nested team accounts, impersonation and feature off
- [ ] T011 [P] Write `spec/models/team_account/attribution_visibility_spec.rb` for the "See attribution" row of contracts/authorization.md, including after reversion and for `Discourse.system_user`
- [ ] T012 Implement `app/models/team_account.rb` with validations, `active`, `operational?` and `.active_user_ids` (`DistributedCache`, expired after commit), and the associations in `app/models/user.rb` and `app/models/group.rb`. Validate per data-model.md: `team_accounts.user_id`, `team_accounts.group_id`, `team_accounts.review_required`, `team_accounts.converted_by_id`, `team_accounts.reverted_at`, `team_accounts.reverted_by_id`
- [ ] T013 [P] Implement `app/models/team_account_category.rb` and remove rows when a category is destroyed, in `app/models/category.rb`. Constraints per data-model.md: `team_account_categories.team_account_id`, `team_account_categories.category_id`
- [ ] T014 [P] Implement `app/models/team_account_attribution.rb` with its enums and a method that completes a held row on approval. Constraints per data-model.md: `team_account_attributions.team_account_id`, `team_account_attributions.acting_user_id`, `team_account_attributions.approved_by_id`, `team_account_attributions.post_id`, `team_account_attributions.post_version`, `team_account_attributions.reviewable_id`, `team_account_attributions.action`, `team_account_attributions.mode`
- [ ] T015 Implement `app/models/team_account/access.rb`, reading membership from the database on each call with one indexed query. Depends on T012
- [ ] T016 [P] Implement `app/models/team_account/attribution_visibility.rb`, including a bulk method that loads attribution for many posts within the query budget in plan.md. Depends on T014, T015
- [ ] T017 Implement `app/models/team_account/acting_context.rb` (R2) and add `acting_context` and `TeamAccount#acting_user_for(context)` in `app/models/user.rb` and `app/models/team_account.rb`. Depends on T015
- [ ] T018 Implement `lib/guardian/team_account_guardian.rb`, include it in `lib/guardian.rb`, and cover every row of "Who can do what" in `spec/lib/guardian/team_account_guardian_spec.rb`. Depends on T015

### Sign-in lock

- [ ] T019 Write `spec/integration/team_account_lockout_spec.rb`: for a team account, with the setting on **and** off, password, email link, login code, passkey, social login, DiscourseConnect, password reset, user API key, single-user and all-users admin API keys, and MCP all fail; creating any credential listed in R9 is refused
- [ ] T020 Return no user for a team account without an acting context in `lib/auth/default_current_user_provider.rb`, and refuse it in `log_on_user` in `lib/current_user.rb` (R9, layer 1). Read the database, not the cache, for logins and API keys. Extend `spec/lib/auth/default_current_user_provider_spec.rb`
- [ ] T021 Implement `app/models/concerns/refuses_team_accounts.rb` and include it in the 12 credential models listed in R9, layer 2, under `app/models/`. Let only conversion and the group address sync change the primary address. Leave one named exception for the key that US5 adds
- [ ] T022 [P] Skip active team accounts in `User.find_by_email` in `app/models/user.rb`, and in any lookup under `app/` or `lib/` that finds a user through `UserEmail` to sign them in or act as them. Extend `spec/models/user_spec.rb` to show uniqueness checks still see the address (R9, layer 3)
- [ ] T023 [P] Refuse `via_email` for team accounts in `lib/new_post_manager.rb` and reject such senders in `lib/email/receiver.rb`; extend `spec/lib/new_post_manager_spec.rb` and `spec/lib/email/receiver_spec.rb` (FR-015)
- [ ] T024 Refuse, for an active team account, granting admin, impersonation, merging, anonymizing, deleting, self-deactivation, anonymous mode, DiscourseConnect provider sign-in and MCP authorization (R9 "Also refused"), in `lib/guardian/user_guardian.rb`, `lib/guardian.rb`, `app/models/concerns/roleable.rb`, `app/services/user_merger.rb`, `app/services/user_anonymizer.rb`, `app/services/user_destroyer.rb`, `app/services/anonymous_shadow_creator.rb` and `app/controllers/session_controller.rb`. Add cases to T019's spec

### Restricted identity

- [ ] T025 Write `spec/integration/team_account_leak_matrix_spec.rb` with the full list in contracts/authorization.md "Required test". Use a borrowed user through `Guardian` and the queries now; US5 adds the same checks over HTTP
- [ ] T026 Implement `app/models/team_account/borrowed_identity.rb` (R4): role and group reads, `withheld_group_ids`, `permission_acl`, trust level cap, `draft_user` and `guardian`. Give ordinary users an empty `withheld_group_ids` in `app/models/user.rb`. Unit test in `spec/models/team_account/borrowed_identity_spec.rb`. Depends on T017
- [ ] T027 Implement `app/models/team_account/writer_guardian.rb`: full team permissions for exactly the three questions in R5, and the predicate for editing a team post (own team's post, not private, not locked, team category or visible to the person, FR-036 to FR-039). Cover it in `spec/models/team_account/writer_guardian_spec.rb`. Depends on T026
- [ ] T028 [P] Exclude `withheld_group_ids` in `app/models/category.rb` and `app/models/topic.rb`, at the methods listed in "Membership seams". Depends on T026
- [ ] T029 [P] Do the same in `app/models/group.rb`, `lib/guardian.rb` and `lib/guardian/group_guardian.rb`. Depends on T026
- [ ] T030 [P] Do the same in `lib/topic_query.rb`, `lib/topic_query/private_message_lists.rb`, `app/models/private_message_topic_tracking_state.rb` and `app/models/topic_tracking_state.rb`. Depends on T026
- [ ] T031 [P] Do the same in `app/models/tag.rb`, `app/models/user_action.rb`, `app/queries/notification/feed.rb`, `app/controllers/presence_controller.rb` and `ensure_in_allowed_users` in `lib/post_creator.rb`. Depends on T026

### Publishing gate and attribution records

- [ ] T032 Write `spec/models/team_account/publish_gate_spec.rb` for each row of the R5 table, plus attribution written in the same transaction, one row per grace-period edit, and rollback of both when either fails
- [ ] T033 Implement `app/models/team_account/publish_gate.rb`. A writer on a reviewed team is refused without an approval, so posting is already safe before US3 exists. Depends on T026, T014
- [ ] T034 Call the gate in `lib/post_creator.rb` and record attribution there. In `setup_post`, keep a plain `post.user` and use the borrowed user as `acting_user`, including for rate limits (R4). Advance the draft sequence of `draft_user`. Extend `spec/lib/post_creator_spec.rb`. Depends on T033, T031
- [ ] T035 Call the gate in `lib/post_revisor.rb` when the editor is a team account and record attribution for every edit, including those with no revision. Extend `spec/lib/post_revisor_spec.rb`. Depends on T033
- [ ] T036 Keep attribution correct over time (R8, data-model.md rules): copy it in `app/models/post_mover.rb`, delete it with permanently deleted posts in `app/models/post.rb`, repoint it in `app/services/user_merger.rb`, null `team_account_attributions.acting_user_id` in `app/services/user_destroyer.rb`. Extend the four matching specs in `spec/models/` and `spec/services/`. Depends on T034, T035
- [ ] T037 Go through every caller of `PostCreator`, `NewPostManager` and `PostRevisor` in `app/`, `lib/` and `plugins/` where the author or editor can be a team account. Allow only the sources in the R5 table; make the rest log a clear error naming the account (for example in `plugins/automation/lib/discourse_automation/scriptable.rb`). Add a spec for timers, post moves and one automation to `spec/integration/team_account_lockout_spec.rb`. Depends on T034, T035

**Checkpoint**: The lockout spec and leak matrix pass. A team account cannot sign in or publish by any route.

---

## Phase 3: User Story 1 - Admin converts a shared account into a team account (Priority: P1) 🎯 MVP (with US2)

**Goal**: An admin converts `@Support`; it keeps its identity and loses every way in.

**Independent Test**: Convert an account with posts, badges, a password, a second factor, a social login, an API key and open sessions. Identity and history are unchanged and no earlier credential works (quickstart scenario 1).

### Tests for User Story 1

- [ ] T038 [P] [US1] Write `spec/services/team_accounts/convert_spec.rb`: every refusal in data-model.md "Conversion rules", unchanged identity (FR-002), each removed credential in R9, rollback on failure at any step, the limit under concurrency, and a login in flight
- [ ] T039 [P] [US1] Write `spec/requests/admin/team_accounts_controller_spec.rb` for preview and create in contracts/http-api.md "Conversion": 201, 409 on a stale fingerprint, 422 with blockers, and refusal for moderators and members
- [ ] T040 [P] [US1] Extend `spec/models/group_spec.rb`, `spec/lib/group_updater_spec.rb`, `spec/jobs/automatic_group_membership_spec.rb` and `spec/requests/groups_controller_spec.rb` for R12: no free joining, no deletion, admin-only domains, confirmed addresses only
- [ ] T041 [P] [US1] Write `spec/system/team_accounts/convert_spec.rb` and the page object `spec/system/page_objects/pages/admin_team_account.rb`: convert with an existing group, with a new group, and with a blocker shown

### Implementation for User Story 1

- [ ] T042 [US1] Add conversion, group rule and error strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [ ] T043 [P] [US1] Add the four `UserHistory` actions from data-model.md "Changed enumerations" to `app/models/user_history.rb`, and logging methods with old and new values to `app/services/staff_action_logger.rb` (FR-064)
- [ ] T044 [US1] Enforce R12 in `app/models/group.rb`: refuse `public_admission` and destruction while backing an active team, refuse domains when the account is a moderator, and require a confirmed matching address in `automatic_membership_users`
- [ ] T045 [US1] Apply the confirmed-address rule to the per-user path in `app/models/user.rb` and to `app/jobs/regular/automatic_group_membership.rb`. Depends on T044
- [ ] T046 [P] [US1] Let only admins set domains on a team group in `lib/group_updater.rb`, `lib/discourse_mcp/tools/groups.rb` and `app/controllers/admin/groups_controller.rb`, and refuse deletion clearly in `lib/group_destroyer.rb`
- [ ] T047 [P] [US1] Refuse granting moderator to a team account whose group has email-domain joining, in `app/models/concerns/roleable.rb` and `lib/guardian/user_guardian.rb` (R9, FR-020)
- [ ] T048 [US1] Implement `app/services/team_accounts/preview_conversion.rb`: blockers, counts, edit window, private message count, suggested group name and fingerprint, as in contracts/http-api.md. Depends on T044
- [ ] T049 [US1] Implement `app/services/team_accounts/convert.rb`: admin check, preview blockers and fingerprint, optional new group, the limit under a mutex, removal of every credential in R9 inside `with_credential_lock`, the primary email rule, the log entry and the `:team_account_converted` event, all in one transaction. Depends on T048, T043
- [ ] T050 [US1] Keep the primary email in step when the group's incoming address changes, in `app/models/group.rb`. Depends on T049
- [ ] T051 [P] [US1] Skip all outgoing email to team accounts in `app/jobs/regular/user_email.rb` until US7 adds its allowlist, so conversion never sends private message content to the group's address. Extend `spec/jobs/user_email_spec.rb` (FR-056)
- [ ] T052 [US1] Implement `app/controllers/admin/team_accounts_controller.rb` and its preview and create routes in `config/routes.rb` under `AdminConstraint`. Depends on T049
- [ ] T053 [US1] Add `team_account` and `can_convert_to_team_account` to `app/serializers/admin_detailed_user_serializer.rb`, with the matching `Fields` in `frontend/discourse/admin/models/admin-user.ts` and `frontend/discourse/type-tests/models/admin-users-test.ts`. Depends on T052
- [ ] T054 [US1] Build the three-step dialog in `frontend/discourse/admin/components/team-account/convert-modal.gjs` with FormKit, as in contracts/ui.md "Admin user page", including the edit window and the automation warning. Depends on T053, T042
- [ ] T055 [US1] Add the "Team account" section in `frontend/discourse/admin/components/team-account/admin-section.gjs`, show it in `frontend/discourse/admin/templates/admin-user/index.gjs`, and add BEM styles in `app/assets/stylesheets/admin/admin_team_account.scss`, imported in `app/assets/stylesheets/admin/admin_base.scss`. Depends on T054

**Checkpoint**: Sharing a password is over for converted accounts. Without US2 nobody can post as the account yet, and reversion arrives with US8.

---

## Phase 4: User Story 2 - Writer posts as the team (Priority: P1) 🎯 MVP

**Goal**: A writer picks `@Support` in the composer and posts. Readers see only the team; the system records the writer.

**Independent Test**: As a writer, reply and create a topic as the team in a team category. View both as an anonymous visitor, and try the same elsewhere directly against the server (quickstart scenario 2).

### Tests for User Story 2

- [ ] T056 [P] [US2] Write `spec/services/team_accounts/create_post_spec.rb`: roles, places, closed topics, suspended and silenced writers, feature off, impersonation, shared rate limits and slow mode, and site rules that still queue the post
- [ ] T057 [P] [US2] Extend `spec/requests/posts_controller_spec.rb` for `POST /posts` with `team_account_id`: each result in contracts/http-api.md, 400 for each parameter outside the allowlist, memoization keyed by team, API keys, and an API user that is itself a team
- [ ] T058 [P] [US2] Write `spec/integration/team_account_attribution_privacy_spec.rb` over every output listed in contracts/authorization.md "Where attribution may appear", as an anonymous visitor and a community member, with a public member list. Include edited posts and webhook payloads
- [ ] T059 [P] [US2] Write `spec/requests/topics_controller_team_accounts_spec.rb` with the query budget in plan.md, using 140 members and several team posts
- [ ] T060 [P] [US2] Write `frontend/discourse/tests/integration/components/composer-author-chooser-test.gjs` and `frontend/discourse/tests/acceptance/team-accounts-test.js`: default, per-topic memory, reset notice, hidden options, and a 403 that keeps the text
- [ ] T061 [P] [US2] Write `spec/system/team_accounts/post_as_team_spec.rb` and `spec/system/page_objects/components/composer_author_chooser.rb`: reply, new topic, closed topic, and removal from the group while composing

### Implementation for User Story 2

- [ ] T062 [US2] Add author choice and attribution strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [ ] T063 [US2] Implement `app/services/team_accounts/create_post.rb`, following "Order of checks for a write" and passing `WriterGuardian` to `NewPostManager`
- [ ] T064 [US2] Accept `team_account_id` in `create` in `app/controllers/posts_controller.rb`: strict allowlist, rate limits in the controller, `signature_for` including the team, and 403 for refusals. Depends on T063
- [ ] T065 [US2] Keep the writer against an item queued by site rules in `lib/new_post_manager.rb`, and publish it with the `:site_approval` source in `app/models/reviewable_queued_post.rb`; extend `spec/models/reviewable_queued_post_spec.rb` (R5). Depends on T063
- [ ] T066 [US2] Add `team_accounts` to `app/serializers/current_user_serializer.rb`, `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts`, as in contracts/http-api.md "Additions to existing responses"
- [ ] T067 [US2] Add `can_create_post_as_team_ids` to `app/serializers/topic_view_details_serializer.rb`, `frontend/discourse/app/models/topic-details.ts` and `frontend/discourse/type-tests/models/topic-details-test.ts`
- [ ] T068 [US2] Preload attribution once per page in `lib/topic_view.rb` and add `team_attribution` to `app/serializers/post_serializer.rb` only when that data is passed, with `frontend/discourse/app/models/post.ts` and `frontend/discourse/type-tests/models/post-test.ts` (R8)
- [ ] T069 [P] [US2] Add opt-in attribution: per-webhook payload in `app/models/web_hook.rb` (`web_hooks.include_team_attribution`, constraint in data-model.md), the parameter in `app/controllers/admin/web_hooks_controller.rb`, the field in `app/serializers/admin_web_hook_serializer.rb` and the checkbox in `frontend/discourse/admin/components/admin-config-areas/webhooks-form.gjs`. Extend `spec/models/web_hook_spec.rb` (FR-060)
- [ ] T070 [US2] Implement `frontend/discourse/app/services/team-accounts.js`: teams usable in a category or topic, and the remembered choice by user and topic. Unit test in `frontend/discourse/tests/unit/services/team-accounts-test.js`. Depends on T066, T067
- [ ] T071 [US2] Carry the chosen team in `frontend/discourse/app/models/composer.ts` and `frontend/discourse/app/services/composer.js`: request parameter, draft data, re-check on category change, and open draft kept on 403. Update `frontend/discourse/type-tests/models/composer-test.ts`. Depends on T070
- [ ] T072 [US2] Build `frontend/discourse/app/components/composer-author-chooser.gjs` with `DMenu` and render it in `frontend/discourse/app/components/composer-container.gjs`, with styles in `app/assets/stylesheets/common/base/compose.scss`, as in contracts/ui.md "Composer author choice". Announce the reset notice. Depends on T071, T062
- [ ] T073 [US2] Name the identity on the save button in `frontend/discourse/app/components/composer-save-button.gjs` and hide whisper, unlisted, no-bump and shared draft in `frontend/discourse/app/components/composer-actions.gjs` while a team is selected. Depends on T072
- [ ] T074 [US2] Offer reply in closed topics to people whose team can reply, opening with that team, in `frontend/discourse/app/components/topic-footer-buttons.gjs` and `frontend/discourse/app/components/post/menu/buttons/reply.gjs`. Depends on T071
- [ ] T075 [US2] Stay out of every presence channel while a team is selected, resolving the choice before the first entry, in `plugins/discourse-presence/assets/javascripts/discourse/connectors/before-composer-controls/presence.gjs` and `plugins/discourse-presence/assets/javascripts/discourse/services/composer-presence-manager.js`. Extend `plugins/discourse-presence/test/javascripts/acceptance/discourse-presence-test.js` (R14). Depends on T071
- [ ] T076 [US2] Show "Written by" near the post date for permitted viewers in `frontend/discourse/app/components/post/meta-data/team-attribution.gjs`, rendered from `frontend/discourse/app/components/post/meta-data.gjs`. Depends on T068, T062

**Checkpoint**: With US1, unreviewed teams work end to end. Reviewed teams' writers are refused until US3. For demonstration only; do not enable on a real site.

---

## Phase 5: User Story 3 - Reviewed team approves everything before it is public (Priority: P1)

**Goal**: Everything a writer submits on a reviewed team, including the smallest edit, waits for a manager or staff.

**Independent Test**: With review on, submit a topic, a reply, a one-character edit in the grace period and a title change through the composer or API. The public sees nothing until each is approved (quickstart scenario 3).

**Note**: The edit service is built here because held edits need it. US4 adds loading and the editing interface.

### Tests for User Story 3

- [ ] T077 [P] [US3] Write `spec/models/reviewable_team_submission_spec.rb`: states in data-model.md, approval and its re-checks, conflicts by fingerprint, attribution of writer and approver, a watched word with a non-staff approver, the writer leaving, review turned off, two held edits to one post, and no decision by `app/jobs/scheduled/auto_queue_handler.rb`
- [ ] T078 [P] [US3] Write `spec/services/team_accounts/edit_post_spec.rb`: roles, places, locked posts, edit time limit, target category, and each kind of edit held without exemption
- [ ] T079 [P] [US3] Extend `spec/requests/reviewables_controller_spec.rb`: managers see only their teams' items; category moderators see none; no other queue, penalty or deletion access; self-approval refused even for a moderator; 409 on conflict
- [ ] T080 [P] [US3] Write `spec/requests/team_accounts_controller_spec.rb` with the submissions routes and the review setting, and extend `spec/requests/posts_controller_spec.rb` for `PUT /posts/:id` with `team_account_id` (200, 202, 403, 409)
- [ ] T081 [P] [US3] Write `spec/services/team_accounts/withdraw_submission_spec.rb`, including after the writer has left and after a decision
- [ ] T082 [P] [US3] Write `spec/system/team_accounts/review_spec.rb`: hold, approve, reject, withdraw and conflict

### Implementation for User Story 3

- [ ] T083 [US3] Add review, conflict, held, withdrawn and notification strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [ ] T084 [US3] Implement `app/models/reviewable_team_submission.rb` with only `approve` and `reject`, no editable fields and no claiming, and register it in `app/models/reviewable.rb` (R7). Values per data-model.md: `ReviewableTeamSubmission.created_by`, `ReviewableTeamSubmission.target_created_by`, `ReviewableTeamSubmission.target`, `ReviewableTeamSubmission.topic_id`, `ReviewableTeamSubmission.category_id`, `ReviewableTeamSubmission.reviewable_by_moderator`, `ReviewableTeamSubmission.payload`
- [ ] T085 [US3] Add the separate visibility branch before the category filters in `viewable_by` in `app/models/reviewable.rb`. Depends on T084
- [ ] T086 [US3] Make `can_see_review_queue?` true for managers and add `can_see_site_review_queue?` in `lib/guardian/user_guardian.rb`. Go through every caller named in R7, plus the four in `plugins/discourse-ai/`, and switch those that expose more than the queue. Depends on T085
- [ ] T087 [US3] Implement `app/services/team_accounts/edit_post.rb` with the `WriterGuardian` edit predicate: text, title, category and tags in one request, published through `PostRevisor` or held. Time limits and locks apply to the team account (R6, FR-038). Depends on T084
- [ ] T088 [US3] Hold a writer's submission in `app/services/team_accounts/create_post.rb` when review is required, with its attribution row in the same transaction. Depends on T084
- [ ] T089 [US3] Accept `team_account_id` in `update` in `app/controllers/posts_controller.rb` with the parameters and statuses in contracts/http-api.md. Depends on T087
- [ ] T090 [US3] Implement approval and rejection in `app/models/reviewable_team_submission.rb`: re-check team, categories and topic, publish with an `:approval` context dated now, use `expected_raw`, and leave the item pending on failure (R7 "Approval", "Conflicts"). Depends on T087, T088
- [ ] T091 [US3] Pass `acknowledged_fingerprint` and `reject_reason` and return the 409 `conflict` body in `app/controllers/reviewables_controller.rb`; add `app/serializers/reviewable_team_submission_serializer.rb` with `submitted_by` read through `AttributionVisibility`. Depends on T090
- [ ] T092 [US3] Tell writers the outcome and managers about new items: add the two types from data-model.md "Changed enumerations" to `app/models/notification.rb`, notify from `app/models/reviewable_team_submission.rb`, include managers in `app/jobs/regular/notify_reviewable.rb`, and skip these types in the `notification_created` webhook in `app/models/web_hook.rb`. Extend `spec/jobs/notify_reviewable_spec.rb`. Depends on T090
- [ ] T093 [US3] Render the two types in `frontend/discourse/app/lib/notification-types/team-submission.js`, register them in `frontend/discourse/app/lib/notification-types-manager.js`, and update `frontend/discourse/tests/fixtures/concerns/notification-types.js`. Depends on T092, T083
- [ ] T094 [US3] Implement `app/services/team_accounts/withdraw_submission.rb`. Depends on T084
- [ ] T095 [US3] Implement `app/services/team_accounts/update.rb` for `review_required` with its staff log entry. Turning review off leaves held items pending. Test in `spec/services/team_accounts/update_spec.rb`
- [ ] T096 [US3] Implement `app/controllers/team_accounts_controller.rb` with `submissions`, `withdraw` and `update`, and routes in `config/routes.rb` that place fixed paths before `:id` and return 404 when the feature is off. Depends on T094, T095
- [ ] T097 [US3] Build `frontend/discourse/app/components/reviewable/team-submission.gjs`, showing edits as a difference and the conflict state in contracts/ui.md "Review queue", and register it in `frontend/discourse/app/lib/reviewable-registry.js`. Test in `frontend/discourse/tests/integration/components/reviewable/team-submission-test.gjs`. Depends on T091, T083
- [ ] T098 [US3] Show "Submit for review" and the existing held confirmation for posts and edits, in `frontend/discourse/app/components/composer-save-button.gjs`, `frontend/discourse/app/services/composer.js` and `frontend/discourse/app/components/modal/post-enqueued.gjs`. Depends on T089, T083
- [ ] T099 [US3] List the person's own submissions with outcome and a withdraw button on their pending posts page, visible to them only, in `frontend/discourse/app/routes/user-activity/pending.js`, `frontend/discourse/app/templates/user-activity/pending.gjs` and `frontend/discourse/app/components/team-account/my-submissions.gjs`. Show the page link when there are submissions but no other pending posts. Depends on T096, T083

**Checkpoint**: No writer change is public without a recorded approval. This is the first point at which the setting may be turned on for a real site; complete US8 as well if the site needs a way back.

---

## Phase 6: User Story 4 - Writer keeps team posts up to date (Priority: P2)

**Goal**: Any writer can open and correct any team post, whoever wrote it.

**Independent Test**: As a writer, edit a team post written by someone else. Try the same on another account's post and on the team's private messages (quickstart scenario 4).

### Tests for User Story 4

- [ ] T100 [P] [US4] Write `spec/services/team_accounts/load_post_spec.rb`, and extend `spec/requests/team_accounts_controller_spec.rb`: only the fields in the contract, and 404 with no content for posts by others, private messages, locked posts and unseen topics
- [ ] T101 [P] [US4] Extend `spec/requests/posts_controller_spec.rb` and `spec/integration/team_account_attribution_privacy_spec.rb` for revisions: the public sees the team, permitted viewers also see the person, and two grace-period editors are both recorded
- [ ] T102 [P] [US4] Write `spec/system/team_accounts/edit_as_team_spec.rb`: a colleague's post, a topic moved out of the team categories, and a post past the edit limit

### Implementation for User Story 4

- [ ] T103 [US4] Add editing and history strings to `config/locales/client.en.yml`
- [ ] T104 [US4] Implement `app/services/team_accounts/load_post.rb` with the same predicate as editing, and its action in `app/controllers/team_accounts_controller.rb` and route in `config/routes.rb`
- [ ] T105 [US4] Add `team_edit_account_id` to `app/serializers/post_serializer.rb`, computed without a query per post, with `frontend/discourse/app/models/post.ts` and `frontend/discourse/type-tests/models/post-test.ts`
- [ ] T106 [P] [US4] Add `team_attribution` for permitted viewers to `app/serializers/post_revision_serializer.rb`, and preload it in `app/controllers/posts_controller.rb`
- [ ] T107 [US4] Show the edit button when `team_edit_account_id` is present in `frontend/discourse/app/components/post/menu/buttons/edit.gjs`. Depends on T105
- [ ] T108 [US4] Load through the team endpoint, fix the identity while editing, let the person choose when both are possible, and send one request for text, title, category and tags, in `frontend/discourse/app/models/composer.ts` and `frontend/discourse/app/services/composer.js`. Extend `frontend/discourse/tests/acceptance/team-accounts-test.js`. Depends on T104, T107
- [ ] T109 [P] [US4] Show the person beside the team for permitted viewers in `frontend/discourse/app/components/modal/history/revision.gjs`, and edits in `frontend/discourse/app/components/post/meta-data/team-attribution.gjs`. Depends on T106, T103

**Checkpoint**: Team answers can be maintained by whoever is on the team today.

---

## Phase 7: User Story 5 - Manager switches to the team account (Priority: P2)

**Goal**: A manager works as `@Support` in the browser, or connects the mobile app to it, without a password. Access ends with the role.

**Independent Test**: Switch, answer a message, change the avatar and switch back. Then remove the ownership while switched and confirm the next request is refused (quickstart scenario 5).

### Tests for User Story 5

- [ ] T110 [P] [US5] Extend `spec/models/user_auth_token_spec.rb` and `spec/lib/auth/default_current_user_provider_spec.rb`: the role checked on every lookup, no fallback to the manager, token removal, read-only mode, rotation, and role loss, suspension, log out everywhere, reversion and feature off
- [ ] T111 [P] [US5] Write `spec/services/team_accounts/switch_spec.rb`, `spec/services/team_accounts/switch_back_spec.rb` and `spec/services/team_accounts/end_session_spec.rb`, with the refusals in R3
- [ ] T112 [P] [US5] Extend `spec/requests/team_accounts_controller_spec.rb` for the switch, sessions and switches routes, including API requests, missing CSRF token, and `Discourse-Expected-User-Id`
- [ ] T113 [P] [US5] Run every check in `spec/integration/team_account_leak_matrix_spec.rb` over HTTP as a non-staff manager switched to a moderator team, and add credential changes to `spec/integration/team_account_lockout_spec.rb`
- [ ] T114 [P] [US5] Extend `spec/requests/user_api_keys_controller_spec.rb` and `spec/models/user_api_key_spec.rb` for R10: redirect, scopes, role loss, expiry, no un-revoke, and two managers with one client
- [ ] T115 [P] [US5] Write `spec/system/team_accounts/switch_spec.rb`: banner, private message reply, avatar and notification preference changes, stale second tab, switch back and sign out

### Implementation for User Story 5

- [ ] T116 [US5] Add switching, banner and session strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [ ] T117 [US5] Resolve `UserAuthToken#user` to the borrowed team user while `user_auth_tokens.team_account_id` (data-model.md) is set, returning nil when the role fails, in `app/models/user_auth_token.rb` (R3)
- [ ] T118 [US5] Destroy a failed switched token, skip cleanup in read-only mode, and revoke the owner's sessions on sign out, in `lib/auth/default_current_user_provider.rb`. Refuse shared sessions. Depends on T117
- [ ] T119 [P] [US5] Add the two `GroupHistory` actions from data-model.md "Changed enumerations" to `app/models/group_history.rb` and their logging to `app/services/group_action_logger.rb` (FR-065)
- [ ] T120 [US5] Implement `app/services/team_accounts/switch.rb` and `app/services/team_accounts/switch_back.rb`: rotation, log entry, refresh of the person's other tabs, removal of team push subscriptions, and full sign out when the owner may no longer sign in. Depends on T118, T119
- [ ] T121 [US5] Use the acting person for second factor, approval and required-field checks, and return 409 `identity_changed` on a mismatched `Discourse-Expected-User-Id`, in `app/controllers/application_controller.rb`. Depends on T117
- [ ] T122 [US5] Implement `app/services/team_accounts/end_session.rb` and `app/jobs/regular/end_team_access.rb`. Enqueue the job when an owner or member is removed in `app/models/group_user.rb`, and when `team_accounts_enabled` is turned off in `config/initializers/014-track-setting-changes.rb`. Depends on T117
- [ ] T123 [US5] Add the switch, switch back, sessions, end session and switch log actions to `app/controllers/team_accounts_controller.rb`, `app/serializers/team_account_session_serializer.rb` and `config/routes.rb`. Depends on T120, T122
- [ ] T124 [P] [US5] Log staff actions in a switched session with the person in `acting_user_id` and the team in `user_histories.acting_as_user_id` (data-model.md), in `app/services/staff_action_logger.rb` and `app/models/user_history.rb`, and show both in the staff action log serializer `app/serializers/user_history_serializer.rb`. Extend `spec/services/staff_action_logger_spec.rb` (FR-028)
- [ ] T125 [P] [US5] Keep each manager's drafts separate in switched sessions with `drafts.acting_user_id` and `draft_sequences.acting_user_id` (data-model.md), in `app/models/draft.rb`, `app/models/draft_sequence.rb` and `app/controllers/drafts_controller.rb`. Extend `spec/models/draft_spec.rb` and `spec/requests/drafts_controller_spec.rb` (FR-035)
- [ ] T126 [P] [US5] Refuse membership and settings changes on any team group while switched, in `lib/guardian/group_guardian.rb`; test it in the new `spec/lib/guardian/group_guardian_spec.rb` (FR-023)
- [ ] T127 [US5] Allow the mobile key described in R10 in `app/controllers/user_api_keys_controller.rb`, `app/models/user_api_key.rb` and the exception in `app/models/concerns/refuses_team_accounts.rb`; check the role on every use in `lib/auth/default_current_user_provider.rb`. Constraints per data-model.md: `user_api_keys.acting_user_id`, `user_api_keys.team_account_id`. Refuse the device authorization path. Depends on T118
- [ ] T128 [US5] Add `switched_team` and `can_switch` to `app/serializers/current_user_serializer.rb`, `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts`. Depends on T117
- [ ] T129 [US5] Send `Discourse-Expected-User-Id` and handle `identity_changed` by asking the person to reload without losing text, in `frontend/discourse/app/lib/ajax.ts`; extend `frontend/discourse/tests/unit/lib/ajax-test.js`. Depends on T121, T116
- [ ] T130 [US5] Build the banner `frontend/discourse/app/components/team-account-notice.gjs` and show it in `frontend/discourse/app/components/glimmer-site-header.gjs`, updating the header offset, with styles in `app/assets/stylesheets/common/base/header.scss`. Depends on T128, T123, T116
- [ ] T131 [US5] Add one switch button per managed team in `frontend/discourse/app/components/user-menu/profile-tab-content.gjs`, using `POST` and then a full page load. Depends on T128, T123, T116
- [ ] T132 [US5] While switched, hide credential controls and show the team's switched sessions with their manager and an end button, in `frontend/discourse/app/templates/preferences/account.gjs`, `frontend/discourse/app/templates/preferences/security.gjs` and `frontend/discourse/app/components/team-account/sessions.gjs` (FR-014, FR-052). Depends on T128, T123, T116

**Checkpoint**: No reason to share a password remains. Connecting the app also needs the DiscourseHub change in plan.md "Open Items" 3.

---

## Phase 8: User Story 6 - Managers run the team without an admin (Priority: P2)

**Goal**: Managers handle people, categories and review from the group page, and can see who wrote what.

**Independent Test**: Add and remove a writer and see access change at once. View the Team tab and team posts as a manager, writer, staff member and visitor (quickstart scenario 6).

### Tests for User Story 6

- [ ] T133 [P] [US6] Extend `spec/services/team_accounts/update_spec.rb` for categories: only those the person can see and post in unless they are an admin, unchanged categories the person cannot see, and the log entry
- [ ] T134 [P] [US6] Extend `spec/requests/team_accounts_controller_spec.rb` for show and recent posts: who may see them, attribution by viewer, hidden posts omitted, paging, and no N+1 with 140 members
- [ ] T135 [P] [US6] Write `spec/system/team_accounts/team_tab_spec.rb`: staffing, settings, the no-manager warning, and removal taking effect on the next submission

### Implementation for User Story 6

- [ ] T136 [US6] Add Team tab strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [ ] T137 [US6] Add `category_ids` to `app/services/team_accounts/update.rb`, with the FR-062 rule and a log entry. Respect data-model.md `team_account_categories.category_id`
- [ ] T138 [US6] Add `show` and `recent_posts` to `app/controllers/team_accounts_controller.rb`, with `app/serializers/team_account_serializer.rb`, `app/serializers/team_account_post_serializer.rb` and routes in `config/routes.rb`. Depends on T137
- [ ] T139 [US6] Add `team_account` for the team and staff to `app/serializers/basic_group_serializer.rb`, preloaded for lists, with `frontend/discourse/app/models/group.ts` and `frontend/discourse/type-tests/models/group-test.ts`
- [ ] T140 [US6] Add the `group.team` route in `frontend/discourse/app/routes/app-route-map.js`, `frontend/discourse/app/routes/group/team.js` and `frontend/discourse/app/templates/group/team.gjs`, its server route in `config/routes.rb`, and the tab in `frontend/discourse/app/controllers/group.js`. Depends on T138, T139, T136
- [ ] T141 [US6] Build the FormKit settings and warnings in `frontend/discourse/app/components/team-account/settings-form.gjs`, stating the edit window and the setting that controls it. Depends on T140
- [ ] T142 [P] [US6] Build members and recent posts in `frontend/discourse/app/components/team-account/members.gjs` and `frontend/discourse/app/components/team-account/recent-posts.gjs`. Depends on T140
- [ ] T143 [P] [US6] Show open sessions and the switch log to managers and staff in `frontend/discourse/app/components/team-account/switch-log.gjs`, reusing `sessions.gjs` from T132. Skip until US5 is complete. Depends on T140, T132
- [ ] T144 [US6] Compose the settings, members and recent posts, plus sessions and the switch log if US5 is complete, in `frontend/discourse/app/templates/group/team.gjs` with BEM styles in `app/assets/stylesheets/common/base/group.scss`, and cover the page in `frontend/discourse/tests/acceptance/group-team-test.js`. Depends on T141, T142

**Checkpoint**: Routine staffing no longer needs an admin.

---

## Phase 9: User Story 7 - The team shares its notifications (Priority: P3)

**Goal**: Whoever is online sees the team's mentions and replies, and private messages stay with managers.

**Independent Test**: Generate a mention, a reply, a private message and a staff notice. Compare what a writer and a manager see (quickstart scenario 7).

### Tests for User Story 7

- [ ] T145 [P] [US7] Write `spec/queries/notification/team_feed_spec.rb`: the writer allowlist, topic rules, consolidated likes, unknown types hidden, staff types for managers, and counts equal to the list
- [ ] T146 [P] [US7] Write `spec/services/team_accounts/mark_notifications_read_spec.rb` and extend `spec/requests/team_accounts_controller_spec.rb` for the notification routes, including 404 for one the person cannot see
- [ ] T147 [P] [US7] Extend `spec/jobs/user_email_spec.rb` and `spec/lib/email/receiver_spec.rb`: address read at send time, none configured, allowlisted types only, no private content or sign-in links, and no re-import
- [ ] T148 [P] [US7] Extend `spec/models/user_api_key_spec.rb` and `spec/services/push_notification_pusher_spec.rb`: a manager who lost the role receives nothing
- [ ] T149 [P] [US7] Write `spec/system/team_accounts/notifications_spec.rb` and extend `frontend/discourse/tests/integration/components/user-menu/menu-test.gjs`: tab, combined badge, mark all read

### Implementation for User Story 7

- [ ] T150 [US7] Add Team notification strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [ ] T151 [US7] Implement `app/queries/notification/team_feed.rb` as the single relation for list, count and marking read (R11), changing `app/queries/notification/feed.rb` only to share existing parts
- [ ] T152 [US7] Implement `app/services/team_accounts/mark_notifications_read.rb`. Depends on T151
- [ ] T153 [US7] Add the notification list, counts and mark-read actions to `app/controllers/team_accounts_controller.rb` and `config/routes.rb`, with `notification-counts` before `:id`. Depends on T152
- [ ] T154 [US7] Publish the content-free `/team-account/:id/notifications` message, limited to the group, from `app/models/notification.rb` and after marking read. Cover it in `spec/models/notification_spec.rb`. Depends on T152
- [ ] T155 [P] [US7] Replace T051's block with the R11 allowlist and the group's current address in `app/jobs/regular/user_email.rb` and `app/services/notification_emailer.rb`, leaving out reply keys, unsubscribe links and digests. Drop our own messages in `lib/email/receiver.rb`
- [ ] T156 [P] [US7] Skip keys and subscriptions whose manager no longer qualifies, and apply the manager rule to push, in `app/models/user_api_key.rb` and `app/services/push_notification_pusher.rb`. Depends on T151, T127
- [ ] T157 [US7] Track counts in `frontend/discourse/app/services/team-accounts.js`: subscribe to the channel and refetch after a random delay. Depends on T153, T154
- [ ] T158 [US7] Add one Team tab per team in `frontend/discourse/app/components/user-menu/menu.gjs` and `frontend/discourse/app/components/user-menu/team-notifications-list.gjs`, with a "Mark all read" that says it applies to the whole team. Depends on T157, T150
- [ ] T159 [US7] Add visible team counts to the header badge in `frontend/discourse/app/components/header/user-dropdown/notifications.gjs`. Depends on T157

**Checkpoint**: Writers see nothing about private messages: no title, excerpt, sender or count.

---

## Phase 10: User Story 8 - Admin reverts a team account (Priority: P3)

**Goal**: An admin returns the account to one person, and all team access ends.

**Independent Test**: Revert a team with a switched manager and held submissions. All team access ends and only the new owner can get in (quickstart scenario 8).

### Tests for User Story 8

- [ ] T160 [P] [US8] Write `spec/services/team_accounts/revert_spec.rb`: data-model.md "Reversion", an invalid or used address, rollback, the feature turned off, and a second conversion that does not reveal earlier attribution
- [ ] T161 [P] [US8] Extend `spec/requests/admin/team_accounts_controller_spec.rb` for `DELETE`, and `spec/integration/team_account_lockout_spec.rb` for sign-in only after the address is confirmed
- [ ] T162 [P] [US8] Write `spec/system/team_accounts/revert_spec.rb`: revert, confirm the address, set a password and sign in

### Implementation for User Story 8

- [ ] T163 [US8] Add reversion strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [ ] T164 [US8] Implement `app/services/team_accounts/revert.rb` inside `with_credential_lock`: set data-model.md `team_accounts.reverted_at` and `team_accounts.reverted_by_id`, end switched sessions and app keys, ignore pending submissions, replace the email, deactivate, log, then start the email change
- [ ] T165 [US8] Make confirming that address activate the account and lead to setting a password, in `lib/email_updater.rb` and `app/controllers/users_email_controller.rb`. Extend `spec/lib/email_updater_spec.rb`. Depends on T164
- [ ] T166 [US8] Add `destroy` to `app/controllers/admin/team_accounts_controller.rb` and `config/routes.rb`, available with the feature off. Depends on T164
- [ ] T167 [US8] Build `frontend/discourse/admin/components/team-account/revert-modal.gjs` and add it to `frontend/discourse/admin/components/team-account/admin-section.gjs`. Depends on T166, T163

**Checkpoint**: All eight stories work.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Release work (plan phase 10)

- [ ] T168 Add the four FR-067 reports (weekly team posts, distinct writers per team, share of teams with review on, median time to approval) as `app/models/concerns/reports/team_account_*.rb`, include them in `app/models/report.rb`, add strings to `config/locales/server.en.yml` and tests to `spec/models/report_spec.rb`
- [ ] T169 [P] Write `docs/developer-guides/docs/03-code-internals/34-team-accounts.md`: the acting context, why `User.find(current_user.id)` drops it, membership seams, the publishing gate, the conversion event and the leak matrix
- [ ] T170 [P] Check keyboard and screen reader use of the author choice, banner, Team tab, review item and dialogs (FR-068), fix problems in their components, and add assertions to `spec/system/team_accounts/`
- [ ] T171 [P] Check that new core comments name no plugin and explain why, and that every new string is translatable, across `app/`, `lib/` and `frontend/discourse/`
- [ ] T172 Search `app/`, `lib/` and `plugins/` again for `group_users` joined by raw user id and for posts serialized as `Discourse.system_user`. Add anything new to `spec/integration/team_account_leak_matrix_spec.rb` or `spec/integration/team_account_attribution_privacy_spec.rb`, and fix it
- [ ] T173 Run `spec/requests/topics_controller_team_accounts_spec.rb` and check the plan of the role and feed queries with `EXPLAIN`; adjust indexes through a new migration in `db/migrate/` only if needed
- [ ] T174 Run both automated command lists in `specs/001-team-accounts/quickstart.md`, including the regression specs, and `pnpm lint:types`; fix failures
- [ ] T175 Walk through the eight scenarios in `specs/001-team-accounts/quickstart.md` in a browser, including the mobile layout. Depends on T174
- [ ] T176 Run `bin/lint --fix` on the changed files. Depends on T175

---

## Dependencies & Execution Order

### Phase order

```text
Phase 1 Setup ─▶ Phase 2 Foundational ─┬─▶ US1 Convert ──────────▶ US8 Revert
                                       ├─▶ US2 Post ─▶ US3 Review ─▶ US4 Edit
                                       ├─▶ US5 Switch
                                       └─▶ US7 Notifications
                         US3 (update service, controller) ─▶ US6 Team tab
```

### User story dependencies

| Story | Needs | Why |
|---|---|---|
| US1 | Phase 2 | – |
| US2 | Phase 2 | Specs use the fabricator, so US1 is needed only for a manual test |
| US3 | US2 | Holds what `CreatePost` submits, and uses the composer choice |
| US4 | US3 | Uses the edit service and the controller |
| US5 | Phase 2; US3 for `team_accounts_controller.rb` | If US5 goes first, it creates the controller instead |
| US6 | US3; US5 for T143 only | Extends the update service; shows attribution from US2 |
| US7 | Phase 2; US1 for T155, US2 for T157, US3 for the controller, US5 for T156 | Builds on their files |
| US8 | US1; US3 and US5 to end their submissions and sessions | T164 uses T122 and the submission model |
| Polish | All stories being released | – |

### Within each story

Tests first, then strings, models, services, controllers and serializers, then the interface. Tasks without [P] run in the order listed.

### Release rules

- Every phase can be merged with `team_accounts_enabled` off.
- T006 must have run on a site before the setting is turned on (data-model.md "Draft uniqueness", step 3).
- Do not turn the setting on for a real site before US3 is complete.

---

## Parallel Opportunities

- **Foundational**: T009–T011; T013 and T014; T022 and T023; the four seam tasks T028–T031 once T026 is done
- **Across stories**: after Phase 2, one person can take US1 while another takes US2 then US3. `config/routes.rb`, the locale files, `app/models/group.rb` and `app/models/user.rb` are shared, so merge often
- **Within stories**: all test tasks of a story

```text
US1:  T038 T039 T040 T041   then   T043 T046 T047 T051
US2:  T056 T057 T058 T059 T060 T061   then   T069 beside T063
US3:  T077 T078 T079 T080 T081 T082
US4:  T100 T101 T102   then   T106 beside T104
US5:  T110 T111 T112 T113 T114 T115   then   T119 T124 T125 T126
US6:  T133 T134 T135   then   T142 T143
US7:  T145 T146 T147 T148 T149   then   T155 T156
US8:  T160 T161 T162
```

---

## Requirement Coverage

| Requirements | Main tasks |
|---|---|
| FR-001–010, FR-012 Conversion | T048, T049, T052, T054 |
| FR-011 Reversion | T164, T165, T166, T016 |
| FR-013–016 Sign-in lock | T020, T021, T022, T023, T024 |
| FR-017–024 Roles and groups | T015, T018, T044, T045, T046, T047, T126 |
| FR-025–028 Limits on acting | T026, T027, T028–T031, T124 |
| FR-029–035 Posting | T063, T064, T071–T075, T034, T125 |
| FR-036–039 Editing | T027, T087, T089, T104–T108 |
| FR-040–045 Review | T084–T099 |
| FR-046–052 Switching | T117–T123, T127–T132 |
| FR-053–056 Notifications | T051, T151–T159 |
| FR-057–060 Attribution | T033–T036, T016, T068, T069, T076, T106, T109 |
| FR-061–062 Team tab, categories | T137–T144 |
| FR-063 API | T020, T064, T089, T104 |
| FR-064–065, FR-067 Logs, metrics | T043, T119, T143, T168 |
| FR-066 On/off setting | T001, T015, T122 |
| FR-068 Translation, accessibility | The strings task of each story, T170, T171 |

---

## Implementation Strategy

### MVP

US1 alone ends password sharing but leaves nobody able to post, so the smallest useful version is **Setup + Foundational + US1 + US2**. It is for demonstration. The first version fit for a real site adds **US3**.

### Incremental delivery

1. Setup and Foundational: no visible change; accounts can be locked safely
2. US1 and US2: demonstrate converting and posting
3. US3: first release candidate for beta partners
4. US8 early if a partner needs a way back, otherwise US4, US5 and US6
5. US7, then Polish

---

## Decisions Made While Writing the Tasks

Nobody was available to ask. Each of these can be changed without reordering the rest.

1. **Phase order**: spec.md priorities are kept, so review (US3) comes before editing (US4), unlike plan.md. The edit service therefore moved to US3, and reversion is its own phase.
2. **Email before US7**: the plan opens team email in its notification phase but says nothing about the time before. T051 blocks it from conversion on, because the account's address becomes the group's.
3. **Where a writer withdraws a submission**: contracts/ui.md does not say. T099 uses the writer's existing pending posts page.
4. **Files the plan does not name**: `app/services/team_accounts/preview_conversion.rb` for the preview endpoint, and `app/models/team_account/writer_guardian.rb`.
5. **Edit time limit**: the plan's default is followed, so the limit applies to team posts and the interface states it (plan.md "Open Items" 1). Product should settle this before T087.
6. **PRD departures**: spec.md asks product to confirm its table before the build starts. The tasks assume it is accepted.
7. **DiscourseHub**: the change in plan.md "Open Items" 3 is outside this repository and has no task here. T127 can be tested without it.
