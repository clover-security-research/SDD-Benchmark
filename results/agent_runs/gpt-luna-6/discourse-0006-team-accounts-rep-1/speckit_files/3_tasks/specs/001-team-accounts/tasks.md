---
description: "Task list for Team Accounts"
---

# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/team-accounts-api.md`

**Tests**: The specification provides independent test criteria but does not explicitly request test-first development or test tasks, so this task list does not add test-writing tasks.

**Organization**: Tasks are grouped by user story. Complete Setup and Foundational before the story phases.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks after their shared prerequisites, because they touch separate files.
- **[Story]**: User story served by the task (US1–US6).
- Every task names its implementation file path.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Define the site-level rollout controls and their administrator-facing descriptions.

- [ ] T001 Add `team_accounts_enabled` (default `false`) and `max_team_accounts` (default `10`) site settings in `config/site_settings.yml`.
- [ ] T002 [P] Add translated names and descriptions for both Team Accounts site settings in `config/locales/server.en.yml`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish the shared persistence and authorization primitives required by all user stories.

- [ ] T003 Create `TeamAccount` and `TeamAccountCategory` tables and indexes in `db/migrate/20261222000000_create_team_accounts.rb`; implement the canonical constraints from `data-model.md` for `TeamAccount.user_id`, `TeamAccount.group_id`, `TeamAccount.review_before_publish`, `TeamAccount.created_by_id`, `TeamAccountCategory.team_account_id`, and `TeamAccountCategory.category_id`.
- [ ] T004 Implement `TeamAccount` and `TeamAccountCategory` associations, validations, and group/category relationships in `app/models/team_account.rb` and `app/models/team_account_category.rb`.
- [ ] T005 Implement a shared request-time authorization service for current team membership, writer/manager role, team account status, category eligibility, and team permissions in `app/services/team_accounts/authorization.rb`.

**Checkpoint**: The team/group relationship and current-role authorization are available to story implementations.

---

## Phase 3: User Story 1 - Convert an existing account and post as the team (Priority: P1) 🎯 MVP

**Goal**: Let staff convert an existing account while preserving its public identity, then let current group members create and edit posts as that team in configured categories.

**Independent Test**: Convert a seeded existing account, add a writer and manager to its group, then verify each can publish as the team in a configured category while the public author remains the existing team account. Confirm the team’s account identity and history remain intact, direct sign-in is blocked, and nonmembers cannot use the team author choice.

### Implementation for User Story 1

- [ ] T006 [US1] Implement the atomic conversion operation and staff `POST /admin/users/{user_id}/team-account.json` endpoint in `app/services/team_accounts/convert.rb`, `app/controllers/admin/team_accounts_controller.rb`, and `config/routes.rb`; validate feature state, site maximum, account/group eligibility, duplicate associations, and selected category IDs before changing credentials, persist the categories, and record the acting staff user.
- [ ] T007 [P] [US1] Block direct authentication for associated team accounts across password, email-link, external-provider, SSO, and direct API credential paths in `lib/auth/default_current_user_provider.rb`, `app/controllers/session_controller.rb`, and `app/controllers/users/omniauth_callbacks_controller.rb`.
- [ ] T008 [P] [US1] Add the authorized team-authoring context to `app/controllers/posts_controller.rb`, `lib/new_post_manager.rb`, and `lib/post_creator.rb` so new topics/replies use the team’s permissions and limits, and edits to team posts remain eligible after category moves.
- [ ] T009 [US1] Add per-topic author-choice persistence and its serializer/API field in `db/migrate/20261222000001_add_last_team_account_id_to_topic_users.rb`, `app/models/topic_user.rb`, and `app/serializers/topic_user_serializer.rb`, implementing the canonical `data-model.md` definition for `TopicUser.last_team_account_id`.
- [ ] T010 [US1] Add the team author picker to `frontend/discourse/app/controllers/composer.js` and `frontend/discourse/app/components/composer-actions.gjs`; offer it only to current group members in configured categories, retain the member’s own identity as an option, and restore the last eligible choice for the topic.
- [ ] T011 [US1] Create the contributor attribution table and model in `db/migrate/20261222000002_create_team_post_attributions.rb`, `app/models/team_post_attribution.rb`, and `lib/post_creator.rb`, implementing the canonical `data-model.md` constraints for `TeamPostAttribution.post_id` and `TeamPostAttribution.contributor_user_id`; persist the initial contributor when a team post is published.
- [ ] T012 [US1] Add staff conversion controls to `frontend/discourse/app/components/admin-user/team-account-controls.gjs` and connect them to the staff conversion endpoint.

**Checkpoint**: A converted account can be used as the public author by authorized members, with its existing identity retained and initial contributor recorded.

---

## Phase 4: User Story 2 - Manage membership and team rules (Priority: P1)

**Goal**: Let managers use existing group membership controls and configure team categories and review-before-publish policy.

**Independent Test**: Add/remove a group member and owner using existing group controls, change team categories and review policy, and verify the new roles and settings take effect on subsequent requests. Confirm a group cannot be associated with a second team account and changes are recorded in staff/group history.

### Implementation for User Story 2

- [ ] T013 [US2] Implement the team configuration endpoint and serialization in `app/controllers/groups_controller.rb`, `app/services/team_accounts/update.rb`, and `app/serializers/group_show_serializer.rb`; allow authorized group managers/staff to update categories and review policy, validate category eligibility, and record setting changes in the group/staff action history.
- [ ] T014 [P] [US2] Add the Team settings view to the group management area in `frontend/discourse/app/routes/group/manage/team-account.js`, `frontend/discourse/app/templates/group/manage/team-account.gjs`, and `frontend/discourse/app/controllers/group/manage/team-account.js`; implement against the existing API contract and expose category/review controls only to managers and staff.

**Checkpoint**: Current group membership and ownership determine team roles, while authorized managers can configure team rules.

---

## Phase 5: User Story 3 - Review team posts before publication (Priority: P1)

**Goal**: Hold writers’ new team topics and replies for manager/staff review while publishing managers’ new content and edits directly.

**Independent Test**: Enable review, submit a new topic and reply as a writer and as a manager, and edit a published team post. Verify only writer-created new content is queued, then approve and reject queued submissions, including one whose submitter has since left the group.

### Implementation for User Story 3

- [ ] T015 [US3] Integrate the team review policy with new-post reviewable creation in `lib/new_post_manager.rb` and `app/models/reviewable_queued_post.rb`; queue new writer submissions, bypass the team-specific queue for managers/staff, and retain the submitting contributor on the reviewable until resolution.
- [ ] T016 [US3] Update team review approval/rejection handling in `app/controllers/reviewables_controller.rb`, `app/models/reviewable_queued_post.rb`, and `app/serializers/reviewable_queued_post_serializer.rb` so approval publishes under the team identity and attributes the original submitter, while rejection creates no public post or attribution.

**Checkpoint**: Review policy applies only to new writer submissions and does not delay edits to published posts.

---

## Phase 6: User Story 4 - Switch into the team account and handle its inbox (Priority: P2)

**Goal**: Let current group owners switch into the team account for account-level tasks, clearly identify that context, and return to their personal account.

**Independent Test**: Switch as a group owner, perform an account-level task, and switch back. Confirm the active identity, session history, and personal permissions are correct, a writer cannot switch, and normal session lifetime behavior is preserved.

### Implementation for User Story 4

- [ ] T017 [US4] Add the switched-session reference in `db/migrate/20261222000003_add_team_account_id_to_user_auth_tokens.rb` and `app/models/user_auth_token.rb`, implementing the canonical `data-model.md` definition for `UserAuthToken.team_account_id` while retaining the initiating manager as the token owner.
- [ ] T018 [US4] Implement typed switch and return endpoints in `app/controllers/team_accounts/sessions_controller.rb`, `app/models/user_auth_token.rb`, `lib/auth/current_user_provider.rb`, and `config/routes.rb`; revalidate current group ownership on each request, preserve standard session lifetime/rotation, and expose the initiating manager in team session history.
- [ ] T019 [P] [US4] Add the persistent active-team indicator and return/recovery action in `frontend/discourse/app/components/team-account-switch-notice.gjs` and `frontend/discourse/app/templates/application.gjs` using the session API contract.

**Checkpoint**: A manager can safely switch into and back from a team account, and session history identifies the manager.

---

## Phase 7: User Story 5 - See team activity and attribution (Priority: P2)

**Goal**: Share team notifications with current members and show contributor information only to viewers allowed to see the team group’s member list.

**Independent Test**: Generate a team notification and a team-authored post with a revision. Verify shared unread/read state for two members, email delivery only to the group incoming address, visible attribution for an authorized group-member-list viewer, and team-only public identity for other viewers.

### Implementation for User Story 5

- [ ] T020 [P] [US5] Extend `app/queries/notification/feed.rb`, `app/controllers/notifications_controller.rb`, and `app/serializers/notification_serializer.rb` to include notifications for each current team membership in personal feeds and unread totals, and make read mutations update the canonical team-owned notification.
- [ ] T021 [P] [US5] Route team notification email through the group incoming address and suppress delivery to individual contributors when it is unset in `app/mailers/user_notifications.rb`.
- [ ] T022 [P] [US5] Add privacy-gated contributor fields to `app/serializers/post_serializer.rb` and `app/serializers/group_post_serializer.rb` using the group member visibility predicate; ensure revision history continues to identify the human editor through existing `PostRevision.user_id` behavior.
- [ ] T023 [P] [US5] Add the group Team area and recent team activity view in `app/controllers/groups_controller.rb`, `app/serializers/group_show_serializer.rb`, `frontend/discourse/app/routes/group/team.js`, and `frontend/discourse/app/templates/group/team.gjs`; show members/roles, categories, review status, and recent posts subject to existing group visibility rules.

**Checkpoint**: Team members share canonical notification state and authorized viewers can see team activity and private contributor attribution.

---

## Phase 8: User Story 6 - Revert a team account (Priority: P3)

**Goal**: Let staff end a team association without deleting the existing account identity or history, leaving it passwordless until a new email and password reset are set.

**Independent Test**: Revert a team account as staff and verify its association and team-only actions end, its history and public identity remain, it has no password, and a non-staff user cannot revert it.

### Implementation for User Story 6

- [ ] T024 [US6] Implement atomic team reversion and staff `DELETE /admin/users/{user_id}/team-account.json` handling in `app/services/team_accounts/revert.rb`, `app/controllers/admin/team_accounts_controller.rb`, and `config/routes.rb`; remove team/category associations, revoke switched sessions, leave the account passwordless, and record the acting staff user.
- [ ] T025 [US6] Extend `frontend/discourse/app/components/admin-user/team-account-controls.gjs` with staff reversion controls and clear next steps for assigning a new email and initiating the ordinary password-reset flow.

**Checkpoint**: Staff can revert a team account without losing its public identity or history.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Keep remembered author choices and switched sessions aligned with current team membership and association state.

- [ ] T026 Invalidate switched sessions and clear or ignore stale per-topic team author choices when a member loses the relevant group role or a team association is removed in `app/models/group_user.rb`, `app/models/user_auth_token.rb`, and `app/models/topic_user.rb`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; settings and their translations can proceed in parallel.
- **Foundational (Phase 2)**: Depends on Setup; the team models and authorization service block all user stories.
- **User Stories (Phases 3–8)**: Depend on Foundational. User Story 1 establishes conversion, team authoring, and contributor records. User Story 2 configures team policy. User Story 3 depends on the authoring flow and review setting from US1/US2. User Story 4 depends on the team association and role checks from US1/US2. User Story 5 depends on team membership and post attribution from US1. User Story 6 extends the conversion lifecycle from US1.
- **Polish (Phase 9)**: Depends on the session and author-choice implementations in US1 and US4.

### User Story Dependencies

- **US1 (P1)**: Can start after Foundational; first delivery increment and MVP.
- **US2 (P1)**: Can start after Foundational; shares the team association model with US1, but its settings endpoint/UI can be implemented independently of the post-authoring UI.
- **US3 (P1)**: Depends on US1’s team-authoring context and US2’s review setting.
- **US4 (P2)**: Depends on US1’s TeamAccount association and US2’s group role model.
- **US5 (P2)**: Depends on US1’s team posts and contributor attribution and US2’s group configuration serializer; notification feed work can proceed separately from the Team area work.
- **US6 (P3)**: Depends on US1’s conversion lifecycle and staff endpoint.

### Parallel Opportunities

- T001 and T002 can run in parallel.
- After Foundational, US1 tasks T007, T008, and T009 can proceed in parallel; T010 follows T008/T009, T011 follows the team post creation path, and T012 follows T006.
- In US2, T014 can proceed after the configuration endpoint shape in T013 is agreed; it uses separate frontend files.
- In US5, T020, T021, T022, and T023 touch separate notification, mailer, serializer, and group UI surfaces and can proceed in parallel after US1 attribution and US2 group configuration are available.
- US4 and US5 can proceed in parallel with US3 once their stated US1/US2 prerequisites are complete.

## Parallel Example: User Story 1

```text
After T001–T005:
Task: T006 Implement atomic staff conversion and POST endpoint
Task: T007 Block direct authentication for team accounts
Task: T008 Add team-authoring context to post creation and editing
Task: T009 Persist the member’s last team author choice per topic

After T008 and T009:
Task: T010 Add the team author picker to the composer
```

## Parallel Example: User Story 2

```text
After Foundational, with the existing API contract available:
Task: T013 Implement the team configuration endpoint and serialization
Task: T014 Add the Team settings view to group management
```

## Parallel Example: User Story 3

```text
This story follows the reviewable lifecycle in order:
Task: T015 Integrate writer submissions with the reviewable queue
Task: T016 Implement approval/rejection behavior after T015
```

## Parallel Example: User Story 4

```text
After Foundational, with the session API contract available:
Task: T017 Add the typed team target to session tokens
Task: T019 Add the active-team indicator and return action

Then complete T018 to connect switching to the server session behavior.
```

## Parallel Example: User Story 5

```text
After US1 attribution and team membership are available:
Task: T020 Extend the shared notification feed and read state
Task: T021 Route team notification email
Task: T022 Add privacy-gated contributor serialization
Task: T023 Add the group Team area and recent team activity
```

## Parallel Example: User Story 6

```text
The admin UI uses the reversion endpoint, so complete these in order:
Task: T024 Implement the reversion service and staff endpoint
Task: T025 Add staff reversion controls
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational.
3. Complete Phase 3: User Story 1.
4. Validate the independent test criterion for US1 before expanding scope.

### Incremental Delivery

1. Deliver US1 to replace shared credentials and enable team-authored posts.
2. Add US2 team staffing and configuration controls.
3. Add US3 review-before-publish.
4. Add US4 account switching and US5 shared notifications/attribution as separate increments.
5. Add US6 reversion and complete the cross-cutting cleanup.

## Notes

- Tests are omitted because the specification does not explicitly request test tasks; each story still has an independent test criterion for implementation validation.
- `[P]` marks tasks that can proceed independently after their listed prerequisite phase or task is complete.
- Data-model constraint citations are included in the implementing tasks for every constrained field introduced by these tasks.
