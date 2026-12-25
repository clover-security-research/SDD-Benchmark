# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The plan requires tests for each behaviour, [contracts/security-rules.md](contracts/security-rules.md) lists behaviours that tests must pin down, and SC-005 to SC-009 require verification of every route.

**Organization**: Tasks are grouped by user story, in the priority order of spec.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to
- `R1`–`R15` refer to sections of research.md; `FR-` and `SC-` refer to spec.md

## Rules for every task

- Load the matching skill in `.skills/` first: `discourse-migration`, `discourse-service-authoring`, `discourse-site-settings`, `discourse-admin-ui`, `discourse-frontend-conventions`, `discourse-writing-html-css`, `discourse-writing-typescript`, `discourse-writing-rspec-tests` or `discourse-writing-js-tests`.
- Generate migrations with `bin/rails g migration`, so `<timestamp>` below is never typed by hand. Commit the regenerated `db/structure.sql` with each one.
- Do not edit files owned by others in `CODEOWNERS`: JSON:API Kit, `lib/service*`, ui-kit, access control lists, upcoming changes, or `frontend/discourse/app/lib/plugin-api.gjs`. If a task seems to need it, stop and report it.
- When a serializer changes, update the frontend `Fields` interface and its type test in the same change.
- Omit hidden fields from responses; never return them as null.

---

## Phase 1: Setup

**Purpose**: Confirm a working environment and add the switches and strings everything else uses

- [X] T001 Run the prerequisites and the "existing suites" command in specs/001-team-accounts/quickstart.md on the unchanged checkout and note any failures that already exist. Planning ran no code; if Ruby, PostgreSQL or Redis is missing, stop and report it, because no later task can be verified
- [X] T002 Add `enable_team_accounts` (default false, exposed to the client) and `max_team_accounts` (default 10, minimum 0) to config/site_settings.yml, with descriptions in config/locales/server.en.yml (R14, FR-061)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The team account record, the derived role and the shared test support

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create db/migrate/<timestamp>_create_team_accounts.rb and regenerate db/structure.sql. Columns and rules are defined in data-model.md: `team_accounts.user_id`, `team_accounts.group_id`, `team_accounts.review_required`, `team_accounts.converted_by_id`, `team_accounts.created_at`; and in data-model.md: `team_account_categories.team_account_id`, `team_account_categories.category_id`
- [X] T004 [P] Add the five `UserHistory` actions listed in data-model.md to app/models/user_history.rb as staff actions, with labels in config/locales/client.en.yml. Use the next free ids (140 is the highest in this checkout)
- [X] T005 Create app/models/team_account.rb and app/models/team_account_category.rb with associations, validations matching data-model.md: `team_accounts.user_id`, `team_accounts.group_id`, and `role_for(person)` implementing the "Derived: team role" table in data-model.md. The role must be read from the database on each request and be `nil` for the team account itself. Add associations to app/models/user.rb and app/models/group.rb, and removal with the category to app/models/category.rb (FR-009, FR-012, FR-014, FR-016)
- [X] T006 [P] Add spec/fabricators/team_account_fabricator.rb and spec/support/team_account_helpers.rb (build a team with a manager, writer, team category and unreadable category, for ordinary and moderator accounts)
- [X] T007 Create lib/guardian/team_account_guardian.rb and include it in lib/guardian.rb, with `can_manage_team_accounts?` (admins only), `can_act_as_team?`, `can_change_team_settings?` and `can_see_team?`. Every method returns false when `enable_team_accounts` is off (FR-001, FR-010, FR-043)
- [X] T008 Write spec/models/team_account_spec.rb and spec/lib/guardian/team_account_guardian_spec.rb covering each row of the role table, the team account belonging to its own and another team group, staff having no role, and the feature being off

**Checkpoint**: A team account can be represented and its roles derived

---

## Phase 3: User Story 1 - Admin converts a shared account into a team account (Priority: P1) 🎯 MVP

**Goal**: An admin converts an account. Its identity is kept and every old way in stops working.

**Independent Test**: Convert an account that has a password, second factor, linked login, API key and active sessions. Its public profile is unchanged, and none of the old ways in still work.

### Tests for User Story 1

> Write these first and confirm that they fail

- [X] T009 [P] [US1] Write spec/services/team_account/convert_spec.rb: everything preserved under FR-002, everything wiped under FR-003 and FR-004, each refusal in the "Conversion" validation list of data-model.md, an existing or new group, a first manager, two conversions racing for the last slot, and full rollback when a late step fails
- [X] T010 [P] [US1] Write spec/requests/team_account_credentials_spec.rb: every sign-in and credential route under "Direct sign-in" in contracts/security-rules.md is refused for a team account, with the feature on and off, including an admin API key with `Api-Username` set to the team and the device authorisation flow for user API keys
- [X] T011 [P] [US1] Write spec/requests/admin/team_accounts_controller_spec.rb for list, preview and create as in contracts/http-api.md, with refusal for moderators, members and anonymous users, and 404 when the feature is off
- [X] T012 [P] [US1] Write spec/integration/team_account_email_spec.rb: no account, digest or plugin mail reaches a team user's address, and no inbound email creates content as the team (FR-059, FR-060)

### Implementation for User Story 1

- [X] T013 [P] [US1] Create app/models/concerns/not_owned_by_team_account.rb and include it in app/models/user_password.rb, user_second_factor.rb, user_security_key.rb, user_associated_account.rb, single_sign_on_record.rb, email_token.rb, api_key.rb, user_api_key.rb, user_email.rb, email_change_request.rb and mcp_oauth_authorization.rb. It depends only on the `team_accounts` row, never on the site setting, and has one explicit bypass for the team services (R3)
- [X] T014 [US1] Refuse team users in `log_on_user` in lib/current_user.rb and lib/auth/default_current_user_provider.rb, beside the existing `anonymous_shadow?` checks, and in `lookup_api_user`. This is the authoritative layer (R3, FR-008, FR-024)
- [X] T015 [US1] Refuse a team user in `match_email_or_create_user` in app/models/discourse_connect.rb before anything is written, and make `can_issue_independent_credentials?` in lib/guardian/user_guardian.rb false for team users
- [X] T016 [US1] Refuse early with a clear message in app/controllers/session_controller.rb, users_controller.rb, users_email_controller.rb, invites_controller.rb, users/omniauth_callbacks_controller.rb, users/associate_accounts_controller.rb and mcp_oauth_authorizations_controller.rb. Anonymous recovery and login responses must stay the same as for an unknown account
- [X] T017 [P] [US1] Create app/services/team_account/action/wipe_credentials.rb, removing everything listed in FR-003 plus MCP grants and tokens, and replacing all email addresses as in FR-004
- [X] T018 [US1] Create app/services/team_account/convert.rb using the validation order, locks and transaction in data-model.md. Set data-model.md: `team_accounts.converted_by_id`, create the categories, call T017, and publish logout and enqueue jobs only after commit. Group settings are never changed by conversion (FR-001 to FR-007, R3)
- [X] T019 [US1] Add `log_team_account_conversion` to app/services/staff_action_logger.rb and call it from app/services/team_account/convert.rb (FR-062)
- [X] T020 [P] [US1] Block all mail to team users in app/jobs/regular/user_email.rb and lib/email/sender.rb with an allow-list that is empty for now, and reject a team user found from the sender or reply key in lib/email/receiver.rb (R12). This ships with conversion because the new address can be a shared mailbox
- [X] T021 [US1] Refuse deleting, merging (either side) and anonymising a team account in app/services/user_destroyer.rb, app/services/user_merger.rb and app/services/user_anonymizer.rb and the matching checks in lib/guardian/user_guardian.rb. Refuse destroying a team group in app/models/group.rb and lib/guardian/group_guardian.rb. Extend their existing specs in spec/services and spec/models/group_spec.rb (FR-064)
- [X] T022 [US1] Create app/controllers/admin/team_accounts_controller.rb (index, preview, create), app/serializers/team_account_admin_serializer.rb and the admin-only routes in config/routes.rb. The preview returns the counts, staff badge flag, personal message flag and blocking reasons that name the setting to change
- [X] T023 [US1] Add the strings for the admin list, preview, confirmation and refusals to config/locales/client.en.yml and config/locales/server.en.yml
- [X] T024 [US1] Build `/admin/config/team-accounts`: route in frontend/discourse/admin/routes/admin-route-map.js and frontend/discourse/admin/routes/admin-config/team-accounts.js, template frontend/discourse/admin/templates/admin-config/team-accounts.gjs, list and FormKit convert form with preview and confirmation in frontend/discourse/admin/components/admin-config-areas/team-accounts-list.gjs and team-accounts-convert.gjs, and navigation in frontend/discourse/app/lib/sidebar/admin-nav-map.js
- [X] T025 [US1] Write spec/system/team_accounts/convert_spec.rb with a page object in spec/system/page_objects/pages/admin_team_accounts.rb: convert with an existing group, see the preview counts, and be refused for a freely joinable group

**Checkpoint**: Old credentials are dead and the account's public identity is unchanged. Do not convert accounts on a real site yet; see [Implementation Strategy](#implementation-strategy)

---

## Phase 4: User Story 2 - Writer posts as the team (Priority: P1)

**Goal**: A writer picks the team in the composer and posts under its name, gaining no other power.

**Independent Test**: With one team and one writer, reply and create a topic as the team in a team category. Both appear under the team account, and the writer is recorded.

### Tests for User Story 2

- [X] T026 [P] [US2] Write spec/services/team_account/create_post_spec.rb: each condition of FR-018, closed topic and read-only category under FR-019, silenced writer, removed writer, suspended or silenced team account, and an authorship row for every published post
- [X] T027 [P] [US2] Write spec/lib/team_account/persona_spec.rb and spec/lib/team_account/acting_guardian_spec.rb covering each row of "Privilege containment" in contracts/security-rules.md for a moderator team account with a non-staff writer and with a staff writer. Include a check that saving the persona never changes the account's stored roles
- [X] T028 [P] [US2] Add team cases to spec/requests/posts_controller_spec.rb: 400 for each privileged parameter in contracts/http-api.md, identical 404 bodies for unreadable and missing topics, 403 with nothing queued, 429, impersonated and team-account callers refused, and requests by user API key and scoped admin API key (FR-024)
- [X] T029 [P] [US2] Create spec/support/team_account_disclosure_helpers.rb and spec/integration/team_account_disclosure_spec.rb as described under "Disclosure" in contracts/security-rules.md. Start with topic page, post JSON, RSS, search, user actions, notifications, MessageBus and webhooks; US4 to US8 extend it
- [X] T030 [P] [US2] Write spec/integration/team_account_containment_spec.rb: a link to a restricted topic is not expanded, a restricted hashtag is not resolved, a hidden reply target is not revealed, and `@here`, group mentions, watched words and nofollow use the recorded person's limits in the jobs that run after posting (R4, R5, SC-009)

### Implementation for User Story 2

- [X] T031 [US2] Create db/migrate/<timestamp>_create_team_post_authorships.rb, regenerate db/structure.sql and create app/models/team_post_authorship.rb. Columns are defined in data-model.md: `team_post_authorships.post_id`, `team_post_authorships.team_user_id`, `team_post_authorships.author_id`, `team_post_authorships.via`, `team_post_authorships.created_at`
- [X] T032 [P] [US2] Create lib/team_account/persona.rb: a freshly loaded team user with singleton overrides that remove staff-derived privileges unless the person is staff. Do not assign any attribute (R4)
- [X] T033 [P] [US2] Create lib/team_account/posting_policy.rb implementing FR-018 and FR-019: the person's guardian answers reading questions and the unmodified team guardian answers posting questions
- [X] T034 [US2] Create lib/team_account/acting_guardian.rb, routing reading to the person, permitted create and edit questions to T033 and everything else to the persona (FR-021, FR-022)
- [X] T035 [US2] Create app/services/team_account/action/record_authorship.rb, writing the authorship row in the same transaction as the post, so that a failed write publishes nothing (FR-038)
- [X] T036 [US2] Add the acting-as-team options that T037 needs to lib/post_creator.rb: accept the acting guardian, run T035 inside its transaction, and leave drafts alone. Behaviour without the options must not change
- [X] T037 [US2] Create app/services/team_account/create_post.rb with its own allow-list contract. Check the role and T033 again at submission, refuse a hidden `reply_to_post_number`, publish through `NewPostManager` rules and `PostCreator` with the persona, advance the writer's own draft, and return a response built from a reloaded `post.user`. If the site's own rules would hold the post, refuse it with an explanation until T062 can hold it safely; never create a `ReviewableQueuedPost` (FR-017 to FR-024, R4 to R7)
- [X] T038 [US2] Branch at the top of `create` in app/controllers/posts_controller.rb when `team_account_id` is present, before `create_params` is evaluated (R6)
- [X] T039 [US2] Add `TeamAccount.effective_author(post)` in app/models/team_account.rb and use it in app/services/post_alerter.rb (`expand_group_mentions`, `expand_here_mention`), app/jobs/regular/process_post.rb and `Post#add_nofollow?` in app/models/post.rb. It must return `post.user` without a query when the post is not a team post or the feature is unused (R4)
- [X] T040 [US2] Use the recorded person's id for link previews and hashtags on team posts in `Post#markdown_options` in app/models/post.rb and in lib/cooked_processor_mixin.rb. Rebakes must give the same result after the writer has left or been deleted: fall back to anonymous access, never to the team's (R5)
- [X] T041 [P] [US2] Audit the bundled plugins for author privilege checks on a reloaded `post.user`. Fix plugins/discourse-policy/lib/extensions/post_extension.rb or its caller, and plugins/discourse-ai/lib/ai_moderation/spam_scanner.rb, and check automation, poll, discourse-events, discourse-post-voting and discourse-workflows. Add a spec in each changed plugin, and list the plugins checked and the result in specs/001-team-accounts/research.md under R4
- [X] T042 [US2] Add `team_accounts` to app/serializers/current_user_serializer.rb with `id`, `username`, `avatar_template`, `role`, `category_ids` and `review_required`, loaded in one query and only when the feature is on. Update frontend/discourse/app/models/user.ts and frontend/discourse/type-tests/models/user-test.ts. `can_switch` and `unread_count` arrive in T104 and T112
- [X] T043 [US2] Add the strings for the author picker, save button and refusals to config/locales/client.en.yml and config/locales/server.en.yml
- [X] T044 [US2] Add the selected team to frontend/discourse/app/models/composer.ts and frontend/discourse/type-tests/models/composer-test.ts: send `team_account_id`, omit privileged fields, keep the choice in the draft, remember it per person and topic, and reset to "Me" with a message when the category does not allow it
- [X] T045 [US2] Create frontend/discourse/app/components/composer/author-picker.gjs and place it beside the composer action in frontend/discourse/app/components/composer-container.gjs. Name the team in the save button, and hide whisper, no-bump, unlist and shared-draft controls in frontend/discourse/app/components/composer-actions.gjs and frontend/discourse/app/services/composer.js. Add styles to app/assets/stylesheets/common/base/compose.scss
- [X] T046 [P] [US2] Leave and never enter the reply and edit presence channels while the team is selected, in plugins/discourse-presence/assets/javascripts/discourse/components/composer-presence-display.gjs, with a case in plugins/discourse-presence/test/javascripts/acceptance/discourse-presence-test.js (R10, FR-040)
- [X] T047 [P] [US2] Write "Team account" QUnit modules in frontend/discourse/tests/unit/models/composer-test.js and frontend/discourse/tests/integration/components/composer/author-picker-test.gjs: picker visibility, several teams, remembered choice, reset on category change, and hidden controls
- [X] T048 [US2] Write spec/system/team_accounts/post_as_team_spec.rb: reply in a closed topic, create a topic, and find no picker outside the team categories or in a personal message

**Checkpoint**: Writers can post as the team, the writer is recorded, and nothing public names them

---

## Phase 5: User Story 3 - Team staffing follows the group (Priority: P1)

**Goal**: Group membership and ownership are the only controls over access, and they act immediately.

**Independent Test**: Add a person, confirm they can act as the team, remove them, and confirm that every form of access has ended.

### Tests for User Story 3

- [X] T049 [P] [US3] Write spec/integration/team_account_membership_spec.rb: a new member can post on the next request, a removed writer's open composer is refused, suspension, silencing and deactivation end access, and email-domain membership needs a confirmed address and only ever makes writers (FR-013, FR-015, FR-016). T093 adds switched sessions
- [X] T050 [P] [US3] Add team group cases to spec/models/group_spec.rb and spec/models/user_spec.rb for each rule under "While a team account exists" in data-model.md, including the group and moderator changes racing each other

### Implementation for User Story 3

- [X] T051 [US3] Add validations to app/models/group.rb: refuse `public_admission`, and refuse email domains when the team account is a moderator. Lock the `team_accounts` row first and return a message naming the reason through app/controllers/groups_controller.rb (FR-013)
- [X] T052 [US3] Refuse administrator status for a team account, and moderator status while its group has email domains, in app/models/user.rb, app/models/concerns/roleable.rb and lib/guardian.rb, using the same lock (FR-011)
- [X] T053 [US3] Update the team user's email when `Group#incoming_email` changes in app/models/group.rb, through the bypass in T013 and without sending confirmation mail (FR-004)
- [X] T054 [US3] Confirm that membership and ownership changes on a team group still appear in the group's log, and add the case to spec/requests/groups_controller_spec.rb (FR-063)

**Checkpoint**: Managers staff the team from the existing group page with no admin involved

---

## Phase 6: User Story 4 - Review before publish (Priority: P1)

**Goal**: With review on, nothing a writer submits is visible until a manager or staff member approves it.

**Independent Test**: With review on, submit a topic, a reply and an edit as a writer. None is publicly visible until approved.

This phase includes the server side of editing (`EditPost`), because held edits are part of the review guarantee. Until T063 exists, editing as the team is not possible at all, so no unreviewed route opens.

### Tests for User Story 4

- [X] T055 [P] [US4] Write spec/services/team_account/edit_post_spec.rb: FR-025 to FR-027, one row per edit for grace-period edits by two people, a locked post, title, tags, category and text held or published as one unit, and a stale `original_text`
- [X] T056 [P] [US4] Write spec/integration/team_account_review_spec.rb covering every rule under "Review" in contracts/security-rules.md and each arrow of the submission diagram in data-model.md. Include one-character edits within the grace period, moderator team accounts, API submissions, review turned off with items pending, a writer who has left, and the published version staying unchanged and visible while an edit is held (FR-031, SC-005)
- [X] T057 [P] [US4] Write spec/models/reviewable_team_submission_spec.rb and add team cases to spec/requests/reviewables_controller_spec.rb: visibility for the writer, manager, other team's manager, category moderator and staff on index, show, count, topics, menu list, update, perform, claims, notes and settings; and 409 for a stale `version` or `fingerprint`

### Implementation for User Story 4

- [X] T058 [US4] Create db/migrate/<timestamp>_create_team_submissions.rb, regenerate db/structure.sql and create app/models/team_submission.rb. Columns are defined in data-model.md: `team_submissions.reviewable_id`, `team_submissions.team_account_id`, `team_submissions.team_user_id`, `team_submissions.author_id`, `team_submissions.kind`, `team_submissions.post_id`, `team_submissions.base_fingerprint`, `team_submissions.site_hold_reason`, `team_submissions.manager_approved_by_id`, `team_submissions.manager_approved_at`, `team_submissions.decided_at`. Include the partial unique index described there
- [X] T059 [US4] Create db/migrate/<timestamp>_create_team_post_edits.rb, regenerate db/structure.sql and create app/models/team_post_edit.rb. Columns are defined in data-model.md: `team_post_edits.post_id`, `team_post_edits.team_user_id`, `team_post_edits.editor_id`, `team_post_edits.post_revision_id`, `team_post_edits.post_version`, `team_post_edits.via`, `team_post_edits.created_at`. Refuse updates to existing rows, apart from the foreign key being nulled
- [X] T060 [US4] Create app/models/reviewable_team_submission.rb with `approve` and `reject` only, no penalty actions, and editable `raw`, `title`, `tags` and `category_id`. Register it in app/models/reviewable.rb. Keep `target` empty until publication, and set `created_by` to the system user and `target_created_by` to the team user, never the writer (R7)
- [X] T061 [US4] Create app/services/team_account/action/submit_for_review.rb, writing the reviewable, its payload and the submission in one transaction. Resubmitting replaces the writer's own pending edit. Validate content first with the persona, so that an invalid item returns 422 and is not queued. No history entry or note may name the writer
- [X] T062 [US4] Hold items in app/services/team_account/create_post.rb when review is on and the person is a writer, before any publishing code runs. Also hold, with data-model.md: `team_submissions.site_hold_reason`, when the site's own rules would hold the post, which replaces the refusal in T037. Evaluate those rules as for an account without the staff exemption when the person is not staff (FR-030, FR-032, FR-036, R8)
- [X] T063 [US4] Create app/services/team_account/edit_post.rb with its own allow-list contract, holding or publishing through `PostRevisor` with the persona, and recording T059 rows in the same transaction. Add the needed acting-as-team options to lib/post_revisor.rb, including no draft advance and no staff grace size. Branch at the top of `update` in app/controllers/posts_controller.rb (FR-025 to FR-028, R4, R6, R9)
- [X] T064 [US4] Create app/services/team_account/action/publish_submission.rb: lock the submission, reviewable and post, compare `version` and `fingerprint`, repeat the category, topic and team posting checks but not the writer's role, publish with the author's persona limits dated now, and record the writer as author and the approver in the review history. Return a visible reason when blocked (FR-035, R7)
- [X] T065 [US4] Handle site-held items in app/models/reviewable_team_submission.rb: a non-staff approval sets data-model.md: `team_submissions.manager_approved_by_id` and `team_submissions.manager_approved_at` and leaves the item pending; staff approval publishes; any content change clears the recorded approval and evaluates the site rules again (FR-036, R8)
- [X] T066 [US4] Add the manager branch and the category moderator exclusion to `viewable_by` in app/models/reviewable.rb, and include managers in `can_see_review_queue?` in lib/guardian/user_guardian.rb. Check every other `viewable_by` override, including plugins/chat/lib/chat/reviewable_extension.rb (FR-033, FR-034, R7)
- [X] T067 [US4] Limit non-staff managers in app/controllers/reviewables_controller.rb, reviewable_notes_controller.rb and reviewable_claimed_topics_controller.rb to viewing, editing, approving and rejecting their own team's items. Require `fingerprint` on approval of an edit. Refuse a writer who is also a category moderator
- [X] T068 [US4] Include managers by user id, not by group, in `Reviewable#notify_users` in app/models/reviewable.rb and in app/jobs/regular/notify_reviewable.rb. Extend spec/jobs/notify_reviewable_spec.rb to show that writers receive nothing
- [X] T069 [US4] Add notification types `team_submission_approved` and `team_submission_rejected` to app/models/notification.rb, after checking that the ids in data-model.md are still free, and notify the writer in their own account from T064 and on rejection. Add renderers in frontend/discourse/app/lib/notification-types/ (FR-037)
- [X] T070 [US4] Create app/serializers/reviewable_team_submission_serializer.rb with `submitted_by`, proposed content, current published content and its `fingerprint`, any staff approval still needed, and the blocked reason. For a manager who cannot read the topic, omit its title and published text and offer reject only. Update frontend/discourse/app/models/reviewable.ts and frontend/discourse/type-tests/models/notification-review-invite-test.ts
- [X] T071 [US4] Create app/services/team_account/update_settings.rb for `review_required` and `category_ids` following `PUT /team-accounts/:id` in contracts/http-api.md, with a staff log entry for each change through app/services/staff_action_logger.rb. Cover it in spec/services/team_account/update_settings_spec.rb (FR-029, FR-043, FR-062)
- [X] T072 [US4] Create app/controllers/team_accounts_controller.rb with `show`, `update` and `submissions`, app/serializers/team_account_serializer.rb and app/serializers/team_submission_serializer.rb, and routes in config/routes.rb. Write spec/requests/team_accounts_controller_spec.rb for the three actions
- [X] T073 [US4] Add the strings for review, submission status, both notifications and the Team tab to config/locales/client.en.yml and config/locales/server.en.yml
- [X] T074 [P] [US4] Create frontend/discourse/app/components/reviewable/team-submission.gjs with a diff for edits, and register it in frontend/discourse/app/lib/reviewable-registry.js, frontend/discourse/app/lib/reviewable-types-manager.js and frontend/discourse/app/helpers/reviewable-status.js. On 409, reload the item and show the new comparison before approval is possible again. Add frontend/discourse/tests/integration/components/reviewable/team-submission-test.gjs with "Team account" in the module name
- [X] T075 [US4] Create the first version of the Team tab: frontend/discourse/app/routes/group/team.js, frontend/discourse/app/templates/group/team.gjs, the route in frontend/discourse/app/routes/app-route-map.js and the tab in frontend/discourse/app/controllers/group.js. Show the review switch to managers and staff, and a writer's own submissions with their status
- [X] T076 [US4] State in the composer when a post will wait for approval, and show the pending result after submission, in frontend/discourse/app/components/composer/author-picker.gjs and frontend/discourse/app/services/composer.js
- [X] T077 [US4] Extend spec/integration/team_account_disclosure_spec.rb with pending items, review MessageBus messages, reviewable webhooks, history and approval notifications, and write spec/system/team_accounts/review_spec.rb: a writer submits, a manager edits and approves, and a changed post blocks approval until it is viewed again

**Checkpoint**: All P1 stories work. The approval guarantee holds for topics, replies and edits

---

## Phase 7: User Story 5 - Writer edits a team post (Priority: P2)

**Goal**: Any writer can correct the team's posts from the topic page, and the public history names only the team.

**Independent Test**: One writer publishes a team post and another edits it. The public history names only the team.

**Depends on**: US4 for `EditPost` (T063)

### Tests for User Story 5

- [X] T078 [P] [US5] Add `GET /team-accounts/:id/posts/:post_id` cases to spec/requests/team_accounts_controller_spec.rb: a team post, a post whose topic left the team categories, another author's post, a personal message and an unreadable topic. The last three return the same 404 and never the source text (FR-025)
- [X] T079 [P] [US5] Write spec/system/team_accounts/edit_as_team_spec.rb: edit a former colleague's post, change title and tags, be refused a move outside the team categories, and see the team as editor in public history

### Implementation for User Story 5

- [X] T080 [US5] Add the source endpoint to app/controllers/team_accounts_controller.rb and config/routes.rb, returning the fields in contracts/http-api.md including the caller's own pending edit
- [X] T081 [US5] Add `can_edit_as_team` to app/serializers/post_serializer.rb, computed from data already loaded for the topic so that it adds no query per post. Update frontend/discourse/app/models/post.ts and frontend/discourse/type-tests/models/post-test.ts
- [X] T082 [US5] Use the team path from frontend/discourse/app/components/post/menu/buttons/edit.gjs and frontend/discourse/app/models/composer.ts: load the source from T080, send every topic and post change in one `PUT /posts/:id`, and show the picker only when the person can edit both ways. Add "Team account" cases to frontend/discourse/tests/unit/models/composer-test.js and frontend/discourse/tests/integration/components/post/menu/ (R6)

**Checkpoint**: Team answers can be kept current by anyone on the team

---

## Phase 8: User Story 6 - Internal attribution (Priority: P2)

**Goal**: Managers and staff see who wrote each team post. Nobody else can find out.

**Independent Test**: View the same team post, its history and its data as an anonymous visitor, a member, a writer, a manager and a moderator, and compare what each receives.

### Tests for User Story 6

- [X] T083 [P] [US6] Extend spec/integration/team_account_disclosure_spec.rb to every surface listed under "Disclosure" in contracts/security-rules.md, for all five viewers, including edit history, user archive exports and payloads serialised as the system user (SC-006)
- [X] T084 [P] [US6] Add authorship cases to spec/models/post_mover_spec.rb, spec/services/post_owner_changer_spec.rb, spec/services/user_merger_spec.rb, spec/services/user_anonymizer_spec.rb and spec/lib/post_destroyer_spec.rb (R9)

### Implementation for User Story 6

- [X] T085 [US6] Add `can_see_team_authorship?` to lib/guardian/team_account_guardian.rb: the team's managers, staff, and writers for their own posts and edits. It is false for anonymous users, for the system user and when the feature is off (R10, FR-039)
- [X] T086 [US6] Add `team_author` to app/serializers/post_serializer.rb and preload it for the page in lib/topic_view.rb with at most one query. Show it only while the post still belongs to the recorded team user. Update frontend/discourse/app/models/post.ts and frontend/discourse/type-tests/models/post-test.ts
- [X] T087 [US6] Add `team_editors` to app/serializers/post_revision_serializer.rb from the T059 rows, listing every person whose edit folded into the revision
- [X] T088 [US6] Copy authorship and edit rows when posts move in app/models/post_mover.rb, delete the authorship row on ownership change in app/services/post_owner_changer.rb and on permanent deletion in lib/post_destroyer.rb, and reassign a merged writer's rows in app/services/user_merger.rb, including submissions (R9)
- [X] T089 [US6] Create db/migrate/<timestamp>_add_include_team_author_to_web_hooks.rb for data-model.md: `web_hooks.include_team_author`, and regenerate db/structure.sql. Add the author explicitly in app/models/web_hook.rb and app/serializers/web_hook_post_serializer.rb for opted-in webhooks only; payloads shared between webhooks must be built separately. Expose the option through app/controllers/admin/web_hooks_controller.rb, app/serializers/admin_web_hook_serializer.rb, frontend/discourse/admin/models/web-hook.ts and frontend/discourse/admin/components/admin-config-areas/webhooks-form.gjs, with cases in spec/models/web_hook_spec.rb and spec/requests/admin/web_hooks_controller_spec.rb (FR-041)
- [X] T090 [US6] Show "Written by" in frontend/discourse/app/components/post/meta-data.gjs and the people behind an edit in frontend/discourse/app/components/modal/history/revision.gjs. Add strings to config/locales/client.en.yml, styles to app/assets/stylesheets/common/base/topic-post.scss, and "Team account" cases in frontend/discourse/tests/integration/components/post/meta-data-test.gjs
- [X] T091 [US6] Write spec/system/team_accounts/attribution_spec.rb: a manager sees the writer on the post and in its history, and a member sees neither

**Checkpoint**: "Who wrote this?" is answerable inside the team and only there

---

## Phase 9: User Story 7 - Manager switches to the team (Priority: P2)

**Goal**: An eligible manager works as the team from their own session, without touching its credentials.

**Independent Test**: Switch, read and answer a message, change the avatar, switch back. Then confirm that no credential of the team account can be created or changed on the way.

### Tests for User Story 7

- [X] T092 [P] [US7] Write spec/lib/team_account/switch_eligibility_spec.rb and add switched-session cases to spec/models/user_auth_token_spec.rb and spec/lib/auth/default_current_user_provider_spec.rb for every condition under "Switch eligibility" in contracts/security-rules.md. Include read-only mode, rotation, sign-out, "sign out of all devices", last-seen and IP, and two managers in several browsers (FR-044, FR-050, FR-053)
- [X] T093 [P] [US7] Write spec/requests/team_account_switching_spec.rb: switch, switch back, forbidden origins under FR-045, no parameter affecting the return account, loss of ownership at the next request including MessageBus polling, every "Allowed" and "Refused" item under "While switched" (FR-048, FR-049), and switched posts and edits through both `PUT /posts/:id` and `PUT /t/:id` recorded against the manager. Add the switched cases to spec/integration/team_account_membership_spec.rb (SC-007)
- [X] T094 [P] [US7] Add team connection cases to spec/requests/user_api_keys_controller_spec.rb and spec/services/hub_push_notification_pusher_spec.rb: only the DiscourseHub redirect and four scopes, no `one_time_password`, the device flow refused, and no push after eligibility is lost (FR-051, R13)

### Implementation for User Story 7

- [X] T095 [US7] Create db/migrate/<timestamp>_add_team_manager_id_to_user_api_keys.rb for data-model.md: `user_api_keys.team_manager_id`; db/migrate/<timestamp>_add_switched_team_account_id_to_user_auth_tokens.rb for data-model.md: `user_auth_tokens.switched_team_account_id`; and db/migrate/<timestamp>_add_team_manager_id_to_user_histories.rb for data-model.md: `user_histories.team_manager_id`. Put concurrent indexes on the last two tables in their own migrations and regenerate db/structure.sql
- [X] T096 [P] [US7] Create lib/team_account/switch_eligibility.rb as the only definition of eligibility, returning a reason. Use the site's existing second-factor and external-login exemption logic for the manager's own account
- [X] T097 [US7] Add the overlay to app/models/user_auth_token.rb: return the team user with a transient `switched_by` while T096 passes, otherwise return nil and destroy the token, or only refuse in read-only mode. Memoise per instance and clear on `reload` (R2)
- [X] T098 [US7] Handle switched sessions in lib/auth/default_current_user_provider.rb, lib/current_user.rb and lib/auth/session_confirmation.rb: sign-out acts on the token owner only, the IP update is skipped, and the login id distinguishes the switched identity. Skip the second-factor redirect in app/controllers/application_controller.rb (R2)
- [X] T099 [US7] Create app/services/team_account/switch.rb, switch_back.rb and end_session.rb with staff log entries for each switch in and out. Add the routes and actions from the "Switching" table in contracts/http-api.md to config/routes.rb and app/controllers/team_accounts_controller.rb. Switching requires a real browser session and is refused from impersonated, anonymous-mode, switched and API-authenticated ones (FR-044 to FR-047, FR-052, FR-062)
- [X] T100 [US7] Refuse the "While switched" list in app/controllers/users_controller.rb, users_email_controller.rb, users/associate_accounts_controller.rb, export_csv_controller.rb and calendar_subscriptions_controller.rb. Omit email addresses, linked accounts, second factors, passkeys and keys from app/serializers/user_serializer.rb. Refuse entering anonymous mode in app/services/anonymous_shadow_creator.rb and starting impersonation in app/controllers/admin/impersonate_controller.rb. Refuse browser push registration in app/controllers/push_notification_controller.rb, because it would outlast the switch (FR-045, FR-049)
- [X] T101 [US7] Record the manager for posts and edits made while switched by calling T035 and writing T059 rows with `via` set to `switched` from lib/post_creator.rb and lib/post_revisor.rb whenever `switched_by` is present, so that every route is covered. In lib/new_post_manager.rb, send a switched post held by the site's rules through T061 instead of `ReviewableQueuedPost`, which would lose the manager (FR-038, FR-054, R7)
- [X] T102 [US7] Store the manager on staff actions taken while switched in app/services/staff_action_logger.rb and app/models/user_history.rb, and show both in app/serializers/user_history_serializer.rb and the staff action log. Cover direct `UserHistory.create!` callers, for example with a request-scoped value (FR-062)
- [X] T103 [US7] Create app/services/team_account/connect_app.rb and call it from `create` in app/controllers/user_api_keys_controller.rb for a switched session. Drop `one_time_password` from the grant and refuse all other key requests. Check T096 on every request in lib/auth/default_current_user_provider.rb and before each push in app/services/hub_push_notification_pusher.rb, destroying the key on failure. Add the session list and connection removal endpoints to app/controllers/team_accounts_controller.rb, without tokens, key hashes or IP addresses (FR-051, FR-052, R13)
- [X] T104 [US7] Add `can_switch` to the T042 list and `switched_team_account` in app/serializers/current_user_serializer.rb, with frontend/discourse/app/models/user.ts and frontend/discourse/type-tests/models/user-test.ts. A switched session lists no teams of its own
- [X] T105 [US7] Create frontend/discourse/app/components/team-session-notice.gjs and show it in the impersonation notice slot in frontend/discourse/app/components/glimmer-site-header.gjs on every page. Add "Switch to" to frontend/discourse/app/components/user-menu/profile-tab-content.gjs, with guidance when a second factor is required. Reload fully after either switch. Add strings to config/locales/client.en.yml and config/locales/server.en.yml and styles to app/assets/stylesheets/common/base/header.scss
- [X] T106 [US7] Create frontend/discourse/app/components/team-sessions.gjs, listing sessions and app connections with their manager and an end action. Show it, and hide the credential controls, in frontend/discourse/app/templates/preferences/security.gjs, account.gjs and email.gjs while switched
- [X] T107 [US7] Write spec/system/team_accounts/switching_spec.rb (switch, answer a personal message, change the avatar, switch back; be signed out after losing ownership) and "Team account" QUnit modules in frontend/discourse/tests/integration/components/team-session-notice-test.gjs and frontend/discourse/tests/integration/components/team-sessions-test.gjs

**Checkpoint**: Nobody needs the shared password for anything

---

## Phase 10: User Story 8 - Team notifications (Priority: P3)

**Goal**: People on the team see its notifications in their own menu, limited to what each may read.

**Independent Test**: Generate a public mention and a personal message for the team, and compare the Team tab as a writer and as an eligible manager.

**Depends on**: US7 for `SwitchEligibility` (T096)

### Tests for User Story 8

- [X] T108 [P] [US8] Write spec/queries/team_account/notification_feed_spec.rb and spec/requests/team_account_notifications_controller_spec.rb: a writer, an ineligible manager and an eligible manager against public, restricted, personal message, moderation, badge, consolidated and unknown plugin notifications; paging; and marking read one at a time and in bulk without touching unseen rows (FR-056, FR-057)
- [X] T109 [P] [US8] Extend spec/integration/team_account_email_spec.rb with the team notification email: destination, no personal message details, no sign-in, unsubscribe or reply key, nothing sent without an incoming address, and delivery back into the site creating no notification (FR-059, FR-060). Add notification payloads and live updates to spec/integration/team_account_disclosure_spec.rb

### Implementation for User Story 8

- [X] T110 [US8] Create app/queries/team_account/notification_feed.rb with an allow-list of types, matching rows to posts by topic and post number and filtering with the person's guardian. Counts use the same filter (R11)
- [X] T111 [US8] Create app/services/team_account/mark_notifications_read.rb, app/controllers/team_account_notifications_controller.rb and the routes in config/routes.rb as in contracts/http-api.md
- [X] T112 [US8] Add `unread_count` to the T042 list in app/serializers/current_user_serializer.rb and publish a live signal without content from app/models/user.rb and app/models/notification.rb, sent only to people who can see that notification. A personal message must cause no signal at all to ordinary writers. Update frontend/discourse/app/models/user.ts and its type test (FR-056, FR-058)
- [X] T113 [US8] Add the `team_notification` email to app/mailers/user_notifications.rb with a view in app/views/user_notifications/, and allow only this type in app/jobs/regular/user_email.rb and lib/email/sender.rb. Set a header that lib/email/receiver.rb ignores on arrival. Add the text to config/locales/server.en.yml (R12)
- [X] T114 [US8] Create frontend/discourse/app/components/user-menu/team-notifications-list.gjs and add one tab per team in frontend/discourse/app/components/user-menu/menu.gjs, with strings in config/locales/client.en.yml. Combine the counts in frontend/discourse/app/components/header/user-dropdown/notifications.gjs, frontend/discourse/app/instance-initializers/badging.js and frontend/discourse/app/instance-initializers/subscribe-user-notifications.js (FR-055, FR-058)
- [X] T115 [US8] Add "Team account" cases to frontend/discourse/tests/integration/components/user-menu/menu-test.gjs and write spec/system/team_accounts/notifications_spec.rb: a writer reads a reply and it is read for a colleague, and a personal message changes nothing for the writer

**Checkpoint**: The team can respond without switching, and personal messages stay with eligible managers

---

## Phase 11: User Story 9 - Team page (Priority: P3)

**Goal**: The Team tab gives managers settings and an overview, and gives others only what they may see.

**Independent Test**: Open the tab as a manager, change the review setting and categories, and confirm that both take effect and are logged.

**Depends on**: US4 (tab and settings service), US6 (attribution) and US7 (session list)

### Tests for User Story 9

- [X] T116 [P] [US9] Extend spec/requests/team_accounts_controller_spec.rb: `show` for each kind of viewer, including hidden member lists and unreadable categories, and `posts` with paging, own posts only for writers and unreadable posts left out (FR-042)

### Implementation for User Story 9

- [X] T117 [US9] Create app/queries/team_account/recent_posts.rb and add `posts` to app/controllers/team_accounts_controller.rb and config/routes.rb
- [X] T118 [US9] Complete app/serializers/team_account_serializer.rb with writers, managers, readable categories, a count of hidden categories and the `can_*` flags. Bound the member list so that a team of 140 loads quickly
- [X] T119 [US9] Complete frontend/discourse/app/templates/group/team.gjs with members, a FormKit form for review and categories that reports hidden categories, recent posts with writers, and the T106 component. Add strings to config/locales/client.en.yml and styles to app/assets/stylesheets/common/base/group.scss
- [X] T120 [US9] Write spec/system/team_accounts/team_page_spec.rb with a page object in spec/system/page_objects/pages/group_team.rb: a manager changes both settings and finds them in the staff log as an admin, a category the manager cannot read is refused, and a writer sees no controls

**Checkpoint**: Managers run the team from one page

---

## Phase 12: User Story 10 - Admin reverts a team account (Priority: P3)

**Goal**: An admin returns the account to one person, and all team access ends.

**Independent Test**: Revert a team while a manager is switched and an item is pending. All team access ends.

### Tests for User Story 10

- [X] T121 [P] [US10] Write spec/services/team_account/revert_spec.rb and extend spec/requests/admin/team_accounts_controller_spec.rb: required, valid and unused email, no password, reset mail to the new address works, switched sessions and app connections end, pending items become staff-only, old attribution is visible to staff only, the group can be deleted afterwards, reverting works while the site is at its limit, and the account can be converted again

### Implementation for User Story 10

- [X] T122 [US10] Create app/services/team_account/revert.rb in one transaction: set the new email through the T013 bypass, set data-model.md: `team_submissions.team_account_id` to null on pending items, end switched sessions and app connections, delete the `team_accounts` row and write the staff log. Send no mail (FR-010)
- [X] T123 [US10] Make items without a team account decidable by staff only in app/models/reviewable_team_submission.rb and app/models/reviewable.rb, and let staff approval publish them under the original account
- [X] T124 [US10] Add `destroy` to app/controllers/admin/team_accounts_controller.rb and config/routes.rb, a FormKit revert form in frontend/discourse/admin/components/admin-config-areas/team-accounts-revert.gjs, and strings in config/locales/client.en.yml and config/locales/server.en.yml
- [X] T125 [US10] Write spec/system/team_accounts/revert_spec.rb: revert from the admin page while a manager is switched in a second session

**Checkpoint**: Every story works, including exit

---

## Phase 13: Polish & Cross-Cutting Concerns

- [X] T126 [P] Create app/queries/team_account/metrics.rb and an admin-only report in app/models/concerns/reports/team_accounts.rb, registered in app/models/report.rb, with the four aggregates of FR-065 and no writer identity. Cover it in spec/queries/team_account/metrics_spec.rb (R15)
- [X] T127 [P] Write spec/integration/team_account_feature_off_spec.rb: turning the setting off ends switched sessions and app connections, hides every team view and field, returns 404 from the new endpoints, keeps the accounts locked, and restores the teams when turned on again
- [X] T128 [P] Write spec/integration/team_account_performance_spec.rb with `track_sql_queries` for the performance goals in plan.md: no extra query for anonymous requests or with the feature off, and at most one per topic page for attribution and one for the current user's teams
- [X] T129 [P] Write docs/developer-guides/docs/03-code-internals/34-team-accounts.md for plugin authors: use `TeamAccount.effective_author` for author privilege checks, never expose the recorded person, and how switched sessions differ from impersonation
- [X] T130 Search the whole diff for reads of `team_post_authorships`, `team_post_edits`, `team_submissions` and `switched_by` outside the places allowed under "Disclosure" in contracts/security-rules.md. Add a case to spec/integration/team_account_disclosure_spec.rb for any surface not yet covered
- [X] T131 Run `bin/lint --fix` on the changed files and `pnpm lint:types`, then all automated checks in specs/001-team-accounts/quickstart.md, comparing failures with those noted in T001
- [X] T132 Work through the 13 manual scenarios in specs/001-team-accounts/quickstart.md on a running site, timing scenario 1 for SC-003, and record any that could not be run

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup → Foundational → US1 ─→ US10 (basic revert)
                         │
                         ├─→ US3
                         └─→ US2 ─→ US4 ─→ US5
                              │      │
                              ├─→ US6 (edit history part needs US4)
                              └─→ US7 (held switched posts and edit rows need US4)
                                     ├─→ US8
                                     └─→ US9 (also needs US4 and US6)
Polish: after every story that will ship
```

### Links between stories

| Story | Needs | Why |
|---|---|---|
| US1 | Foundational | |
| US2 | US1 | T013 and T014 lock the account that is posted from |
| US3 | US1 | T053 uses the bypass in T013. Its posting tests need US2 |
| US4 | US2 | Persona, posting policy and `CreatePost` |
| US5 | US4 | `EditPost` (T063) |
| US6 | US2, US4 | Authorship rows and edit rows |
| US7 | US2, US4 | T101 uses T035, T059 and T061 |
| US8 | US7 | `SwitchEligibility` decides who sees personal messages |
| US9 | US4, US6, US7 | Extends the tab and shows attribution and sessions |
| US10 | US1 | T122 and T123 also cover submissions (US4), and sessions and connections (US7) |

The stories are not fully independent, because each adds to the same security boundary. Each can still be tested alone once the stories it needs are in place.

### Within each story

- Write the tests first and see them fail
- Migrations and models, then services, controllers and serializers, then interface, then system specs
- Add the story's strings before its interface

### Shared files

These files are touched by several stories, so their tasks must run one after another even in different stories: `config/routes.rb`, `config/locales/*.en.yml`, `db/structure.sql`, `app/controllers/posts_controller.rb`, `app/controllers/team_accounts_controller.rb`, `app/serializers/current_user_serializer.rb`, `app/serializers/post_serializer.rb`, `lib/post_creator.rb`, `lib/post_revisor.rb`, `app/models/reviewable.rb` and `spec/integration/team_account_disclosure_spec.rb`.

---

## Parallel Opportunities

| Story | Tasks that can run together |
|---|---|
| Foundational | T004 beside T003; T006 beside T007, once T005 is done |
| US1 | T009–T012; then T013, T017 and T020 |
| US2 | T026–T030; T032 and T033; T041 and T046 beside the server work |
| US3 | T049 and T050 |
| US4 | T055–T057; T074 once T070 and T073 are done |
| US5 | T078 and T079 |
| US6 | T083 and T084 |
| US7 | T092–T094; T096 beside T095 |
| US8 | T108 and T109 |
| Polish | T126–T129 |

After US4, one person can take US5 and US6 while another takes US7, coordinating on the shared files above. US3 can run beside US2.

### Example: User Story 2

```bash
# Tests together:
Task: "T026 spec/services/team_account/create_post_spec.rb"
Task: "T027 spec/lib/team_account/persona_spec.rb and acting_guardian_spec.rb"
Task: "T029 spec/integration/team_account_disclosure_spec.rb"
Task: "T030 spec/integration/team_account_containment_spec.rb"

# Then, after T031:
Task: "T032 lib/team_account/persona.rb"
Task: "T033 lib/team_account/posting_policy.rb"
```

---

## Implementation Strategy

### MVP

Setup, Foundational and User Story 1 (T001–T025) are the smallest testable increment: the shared password is gone. **It is for test sites only.** After it, nobody can post as the converted account or read its messages, and there is no way back until US10.

The first increment useful to a beta site is US1 to US7 plus US10. Plan.md advises against converting real accounts before switching exists, because the team's personal messages cannot be read until then.

### Incremental delivery

Everything stays behind `enable_team_accounts`, so each step can merge separately.

1. Setup, Foundational and US1; then US10, as plan.md's delivery order suggests, so that test conversions can be undone. T122 and T123 then gain their submission and session parts as US4 and US7 land
2. US2 and US3, then US6's visible attribution, once US4's edit rows exist
3. US4, then US5
4. US7. Beta can convert real accounts from here
5. US8, US9 and Polish

### Outside confirmations

These cannot be done by whoever implements the tasks, and they are still outstanding:

| Confirmation | From | Affects |
|---|---|---|
| The 12 departures from the PRD in spec.md, due before build | Product manager and engineering lead | All stories; mainly US4, US6 and US7 |
| The product rows of "Decisions to Confirm" in plan.md | Product | T005, T070, T085, T097, T100 |
| DiscourseHub accepts a grant without `one_time_password` | Mobile team | T103 |

---

## Notes

Choices made while generating these tasks, because nobody was available to ask:

- **Server-side editing is in US4, not US5.** US4's own test submits an edit, and the approval guarantee must exist before any edit route does.
- **The first version of the Team tab is in US4.** Otherwise a P1 story would have no way to turn review on in the interface.
- **Until US4, a post that the site's own rules would hold is refused** (T037). The ordinary queue would lose the writer, against FR-038.
- **Switched posts held by the site's rules use the team submission type** (T101), for the same reason.
- **Browser push cannot be registered while switched** (T100). The plan does not mention it, but a registration would keep delivering the team's notifications after the switch ends, against FR-050.
- **Conversion also removes MCP grants** (T017). FR-003 covers "every existing means of access" but does not name them.
