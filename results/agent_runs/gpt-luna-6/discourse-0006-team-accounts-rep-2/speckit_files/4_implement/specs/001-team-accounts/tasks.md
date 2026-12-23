---

description: "Task list for Team Accounts"
---

# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/team-accounts-api.md`

**Tests**: No test tasks are included because the feature specification does not explicitly request test-first or test implementation tasks. Each story includes an independent validation criterion.

**Organization**: Tasks are grouped by user story to support incremental implementation and delivery.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it changes different files and has no unfinished dependency.
- **[Story]**: User story association; setup and foundational tasks have no story label.
- Every task names the implementation file or files.

## Phase 1: Setup (Shared Configuration)

**Purpose**: Add the feature-level site configuration used across the team account lifecycle.

- [X] T001 Add `team_accounts_enabled` (default false) and `max_team_accounts` (default 10) settings and their descriptions in `config/site_settings.yml` and `config/locales/server.en.yml`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Create shared persistence and authorization foundations required by all stories.

- [X] T002 Create the `TeamAccount` migration and model in `db/migrate/<timestamp>_create_team_accounts.rb` and `app/models/team_account.rb`; enforce the canonical definitions for `TeamAccount.id`, `TeamAccount.user_id`, `TeamAccount.group_id`, `TeamAccount.review_before_publish`, `TeamAccount.created_at`, and `TeamAccount.updated_at` in `data-model.md`.
- [X] T003 Create the `TeamAccountCategory` migration and model in `db/migrate/<timestamp>_create_team_account_categories.rb` and `app/models/team_account_category.rb`; enforce the canonical definitions for `TeamAccountCategory.team_account_id`, `TeamAccountCategory.category_id`, and `TeamAccountCategory.created_at` in `data-model.md`, including the unique pair and category lookup indexes.
- [X] T004 [P] Create the `TeamPostAttribution` migration and model in `db/migrate/<timestamp>_create_team_post_attributions.rb` and `app/models/team_post_attribution.rb`; enforce the canonical definitions for `TeamPostAttribution.id`, `TeamPostAttribution.post_id`, `TeamPostAttribution.team_account_id`, `TeamPostAttribution.writer_user_id`, and `TeamPostAttribution.created_at` in `data-model.md` (after T002).
- [X] T005 [P] Create the `TeamAccountSession` migration and model in `db/migrate/<timestamp>_create_team_account_sessions.rb` and `app/models/team_account_session.rb`; enforce the canonical definitions for `TeamAccountSession.id`, `TeamAccountSession.manager_user_id`, `TeamAccountSession.team_account_id`, `TeamAccountSession.user_auth_token_id`, `TeamAccountSession.started_at`, and `TeamAccountSession.ended_at` in `data-model.md`, including active lookup indexes (after T002).
- [X] T006 Implement shared current-role authorization in `app/services/team_accounts/authorization.rb`, resolving writer and manager access from current `GroupUser` membership and owner state for each request.

**Checkpoint**: Persistence, site settings, and current group-role authorization are available for story implementation.

---

## Phase 3: User Story 1 - Convert an existing account (Priority: P1)

**Goal**: Convert and revert an existing user without replacing its public identity or history, while removing direct access to team credentials.

**Independent Test**: Convert an existing account and verify its ID, username, profile, group memberships, and posts remain intact; confirm all previous direct sign-in methods and sessions are refused; revert it and verify password-reset recovery reaches its new email address.

### Implementation for User Story 1

- [X] T007 [US1] Implement transactional conversion and reversion services in `app/services/team_accounts/convert.rb` and `app/services/team_accounts/revert.rb`; enforce feature enablement, account limit, unique user/group links, category validation, incoming-email/no-reply destination, credential and second-factor revocation, email-token invalidation, and session revocation.
- [X] T008 [US1] Reject direct authentication for team users in `lib/auth/current_user_provider.rb`, `lib/auth/default_current_user_provider.rb`, and the configured social and identity-provider authenticators under `lib/auth/`, covering password, email-token, social, and managed identity sign-in paths.
- [X] T009 [US1] Add administrator conversion and reversion endpoints in `config/routes.rb` and `app/controllers/admin/team_accounts_controller.rb`, enforcing administrator authorization and the contract's `201`, `204`, and standard error responses.
- [X] T010 [P] [US1] Add administrator conversion/reversion UI in the existing `frontend/discourse/admin/routes/admin-user/team-account.js`, `frontend/discourse/admin/templates/admin-user/team-account.gjs`, and `frontend/discourse/admin/components/admin-user-team-account-form.gjs` structure, including group and selectable-category inputs and useful server errors.
- [X] T011 [US1] Record conversion and reversion audit events through `app/services/staff_action_logger.rb` and `app/models/user_history.rb` from the conversion/reversion services.

**Checkpoint**: An administrator can safely convert and revert a team identity without losing its public account history.

---

## Phase 4: User Story 2 - Post and edit as the team (Priority: P1)

**Goal**: Let current team members create and edit posts as the team, applying team permissions and limits while retaining private contributor attribution.

**Independent Test**: As a writer and as a manager, create a topic/reply in an eligible category and edit a team post; verify the team is the public author, team permissions and limits apply, attribution records the acting person, and unauthorized viewers cannot see attribution.

### Implementation for User Story 2

- [X] T012 [US2] Expose eligible team author choices only to current group members in configured categories through `app/serializers/category_serializer.rb` and `frontend/discourse/app/components/composer-actions.gjs`; persist the most recently selected author choice per topic in the existing composer state.
- [X] T013 [US2] Extend effective-author handling in `lib/post_creator.rb` and `lib/new_post_manager.rb` so membership authorizes the actor while team permissions, rate limits, slow mode, post counts, notifications, and public authorship use the team user.
- [X] T014 [US2] Extend team post editing in `lib/post_revisor.rb` so current writers and managers can edit team-authored posts using the team's edit limits, grace period, and locked-post rules, including after a post moves outside a configured team category.
- [X] T015 [US2] Persist the initial writer when a team post is published through `app/services/team_accounts/record_post_attribution.rb` and `lib/post_creator.rb`, creating one `TeamPostAttribution` record while preserving the team user as `Post.user_id`.
- [X] T016 [US2] Add visibility-gated team writer and last-editor attribution to standard post responses in `app/serializers/post_serializer.rb`, `app/serializers/basic_post_serializer.rb`, and `app/services/team_accounts/attribution_visibility.rb`; evaluate current group-member visibility for every response.

**Checkpoint**: Team writers and managers can post and edit as the team, with contributor identity available only to eligible viewers.

---

## Phase 5: User Story 3 - Review writer posts before publication (Priority: P2)

**Goal**: Queue new writer-created team content for manager/staff review while allowing manager-created posts and published-post edits to proceed normally.

**Independent Test**: Enable review for a team, submit and approve one writer post, reject another, and confirm that pending content is private, approval publishes as the team with its original writer, managers publish directly, and edits are not queued.

### Implementation for User Story 3

- [X] T017 [US3] Add team-role-aware review decisions in `lib/new_post_manager.rb` and `app/models/reviewable_queued_post.rb`; queue only new team posts by writers when `review_before_publish` is enabled and keep manager submissions direct.
- [X] T018 [US3] Retain `team_account_id` and `writer_user_id` in queued reviewable payloads and transfer them atomically to `TeamPostAttribution` on approval in `app/models/reviewable_queued_post.rb` and `app/services/team_accounts/record_post_attribution.rb`; preserve attribution for rejected/pending records according to the review lifecycle.
- [X] T019 [US3] Authorize team manager and staff review actions in `app/controllers/reviewables_controller.rb` and `app/models/reviewable_queued_post.rb`, rechecking current group ownership for each team review action.

**Checkpoint**: Team review follows the existing review lifecycle and publishes approved items as the team.

---

## Phase 6: User Story 4 - Manage and switch into the team account (Priority: P2)

**Goal**: Derive team roles from group membership, allow managers/staff to configure team settings, and provide secure switch-in/switch-back sessions.

**Independent Test**: Change a member's group role and confirm capabilities update on the next request; switch as an owner, update team account preferences, then switch back and verify the personal identity is restored and session history names the manager.

### Implementation for User Story 4

- [X] T020 [US4] Implement team configuration read/update actions in `app/controllers/team_accounts_controller.rb` and `config/routes.rb`; allow current owners and staff to replace validated selectable categories and update `review_before_publish`, and record review-setting changes through `app/services/staff_action_logger.rb`.
- [X] T021 [US4] Implement switch-in and switch-back transactions in `app/services/team_accounts/switch_session.rb` and `app/services/team_accounts/switch_back_session.rb`, linking manager, team, and active auth token; expire or end records on logout, expiry, revocation, and switch-back.
- [X] T022 [US4] Add switch endpoints and current-session role rechecks in `app/controllers/team_accounts_controller.rb`, `config/routes.rb`, and `lib/auth/default_current_user_provider.rb`; refuse ended, expired, missing, or unauthorized manager links.
- [X] T023 [US4] Add the persistent switched-team indicator and switch-back action in `frontend/discourse/app/components/team-account-session-banner.gjs` and `frontend/discourse/app/components/user-menu/team-account-switch-item.gjs`, using the shared web/mobile session contract.
- [X] T024 [US4] Support team account profile, preference, avatar, and notification-setting changes while switched in `app/controllers/users_controller.rb`, `app/controllers/user_avatars_controller.rb`, and `frontend/discourse/app/routes/preferences/account.js`, retaining normal user validation and authorization.

**Checkpoint**: Owners can switch securely, act as the team, and restore their personal session; current group roles govern all subsequent actions.

---

## Phase 7: User Story 5 - See team activity and shared notifications (Priority: P2)

**Goal**: Share the team's notification feed and expose team membership, settings, recent posts, and attribution only under existing group visibility rules.

**Independent Test**: Read and mark a team notification as a current member and verify shared read state; inspect the Team area and post/webhook attribution as a member-visible viewer and as a viewer who cannot see group members.

### Implementation for User Story 5

- [X] T025 [US5] Add member-authorized team notification list, unread-count, mark-read, and bulk mark-read actions in `app/controllers/team_account_notifications_controller.rb`, `config/routes.rb`, and `app/serializers/notification_serializer.rb`, updating the team user's existing notification rows.
- [X] T026 [US5] Include team notification counts and entries in the current member's notification menu in `app/serializers/current_user_serializer.rb`, `frontend/discourse/app/components/user-menu/notifications-list.js`, and `frontend/discourse/app/components/user-menu/menu.gjs`.
- [X] T027 [US5] Add the group Team area and recent team posts in `app/controllers/groups_controller.rb`, `app/serializers/group_show_serializer.rb`, and `app/serializers/group_post_serializer.rb`, applying existing group visibility rules to members, categories, settings, and posts.
- [X] T028 [US5] Apply the shared attribution visibility predicate to team post/edit webhook payloads in `app/serializers/web_hook_post_serializer.rb`; omit attribution whenever the delivery context cannot establish permission to see group members.
- [X] T029 [US5] Implement the group Team area and recent attributed posts in `frontend/discourse/app/routes/group/team.js`, `frontend/discourse/app/templates/group/team.gjs`, and `frontend/discourse/app/components/group/team-area.gjs`, respecting the visibility and configuration fields returned by the group API.
- [X] T030 [US5] Keep the team user's notification email destination synchronized with the group's configured incoming address, falling back to `SiteSetting.notification_email` when none is configured, through `app/models/team_account.rb`, `app/models/group.rb`, and `app/models/user.rb`.

**Checkpoint**: Current members share notifications; group and external post views expose contributor details only when permitted.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete user-facing strings and cross-cutting feature handling.

- [X] T031 Add translated client strings for team conversion, author selection, review, switching, notifications, and the Team area in `config/locales/client.en.yml`.
- [X] T032 Ensure disabling `team_accounts_enabled` hides team controls and rejects team configuration, posting, review, switching, and notification actions without deleting stored records in `app/services/team_accounts/authorization.rb`, `app/controllers/team_accounts_controller.rb`, and `app/controllers/team_account_notifications_controller.rb`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on the site settings task; blocks all user stories. T004 and T005 can proceed in parallel after T002.
- **User Stories (Phases 3–7)**: Depend on the foundational phase. US3 depends on US2's effective-author and post creation path. US5 depends on US2 attribution and US4's team session/configuration contracts.
- **Polish (Phase 8)**: Depends on all desired stories.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no other story dependency.
- **US2 (P1)**: Starts after Phase 2; uses the shared team account and current-role authorization.
- **US3 (P2)**: Depends on US2's team-author post and attribution path, and on US4's review-setting update endpoint.
- **US4 (P2)**: Starts after Phase 2; no dependency on US1 or US2 for session and settings work.
- **US5 (P2)**: Depends on US2's attribution policy and US4's team configuration/session contract.

### Parallel Opportunities

- T001 and T002 can proceed in parallel.
- T004 and T005 can proceed in parallel after T002; T003 follows T002.
- After Phase 2, US1 and US4 can proceed independently. US2 can also proceed independently of them, with file-level coordination required where changes later touch shared controllers.
- Within US1, T010 can proceed in parallel with backend service/auth work after the endpoint contract is settled.
- Within US2, T014 and T015 touch separate implementation files and can proceed in parallel after T013's author semantics are defined.
- Within US5, T028 and T030 can proceed in parallel with the group page and notification UI tasks.

## Parallel Example: User Story 1

```text
Task: T007 Implement transactional convert/revert services in app/services/team_accounts/convert.rb and revert.rb
Task: T008 Reject direct team-user authentication in lib/auth/current_user_provider.rb, lib/auth/default_current_user_provider.rb, and provider authenticators
Task: T010 Build the administrator conversion form in frontend/discourse/app/components/admin-user/team-account-form.gjs after the endpoint contract is agreed
```

## Parallel Example: User Story 2

```text
Task: T014 Implement team edit behavior in lib/post_revisor.rb after T013 establishes effective-author semantics
Task: T015 Persist initial writer attribution through app/services/team_accounts/record_post_attribution.rb and lib/post_creator.rb
Task: T016 Add visibility-gated attribution to post serializers in app/serializers/post_serializer.rb and basic_post_serializer.rb
```

## Implementation Strategy

### MVP First (P1 Stories)

1. Complete Phase 1 and Phase 2.
2. Complete US1 to convert/revert identities safely.
3. Complete US2 to deliver the core team posting and editing value.
4. Validate both P1 stories independently before beginning P2 capabilities.

### Incremental Delivery

1. Deliver conversion and team posting/editing (US1 and US2) as the minimum usable release.
2. Add review-before-publish (US3).
3. Add manager configuration and switched sessions (US4).
4. Add shared notifications and Team activity views (US5).
5. Complete cross-cutting strings and feature-disable behavior.

## Notes

- `[P]` means the task changes separate files and has no unfinished dependency.
- Each story's independent test criterion is stated at the start of its phase; test implementation tasks are omitted unless requested by the feature specification.
- `data-model.md` is the canonical source for all new entity fields and constraints; the foundational schema/model tasks cite each constrained field explicitly.
