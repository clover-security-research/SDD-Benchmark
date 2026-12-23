---
description: "Task list for Team Accounts implementation"
---

# Tasks: Team Accounts

**Input**: Design documents from /specs/001-team-accounts/

**Prerequisites**: plan.md and spec.md; supporting decisions and interfaces in research.md, data-model.md, contracts/team-accounts-api.md, and quickstart.md.

**Tests**: No test-writing tasks are included. The specification defines independent test criteria but does not explicitly request test implementation or a TDD workflow.

**Organization**: Tasks are grouped by user story. Dependencies are called out where a story builds on another story's implementation.

## Phase 1: Setup

**Purpose**: Add the feature-wide controls used by conversion and all team operations.

- [X] T001 Add the enablement setting with beta default off and general-availability default on, plus the maximum setting defaulting to 10, with descriptions in config/site_settings.yml and config/locales/server.en.yml

---

## Phase 2: Foundational

**Purpose**: Create the shared team configuration model and live group-role authorization used by every story.

- [X] T002 Create the TeamAccount and TeamAccountCategory schema, foreign keys, and unique indexes in db/migrate/20261222000001_create_team_accounts.rb; implement the canonical fields and constraints from data-model.md: TeamAccount.id, TeamAccount.user_id, TeamAccount.group_id, TeamAccount.review_required, TeamAccount.created_by_id, TeamAccount.timestamps, TeamAccount user/group uniqueness, TeamAccountCategory.team_account_id, TeamAccountCategory.category_id, and the TeamAccountCategory composite uniqueness
- [X] T003 Add TeamAccount and TeamAccountCategory associations, lifecycle validations, and category configuration behavior in app/models/team_account.rb and app/models/team_account_category.rb, following the constrained definitions in data-model.md: TeamAccount.user_id, TeamAccount.group_id, TeamAccount.review_required, TeamAccount.created_by_id, TeamAccountCategory.team_account_id, and TeamAccountCategory.category_id
- [X] T004 Add Guardian helpers that derive writer and manager access from current GroupUser membership and ownership, and member-list visibility from can_see_group_members?, in lib/guardian.rb

**Checkpoint**: Site controls, persisted team configuration, and live role checks are ready for the story work.

---

## Phase 3: User Story 1 - Convert an existing account (Priority: P1) 🎯 MVP

**Goal**: Convert and revert existing users in place while preserving identity/history, removing direct sign-in, and keeping group membership as the role source.

**Independent Test**: Convert an eligible existing account and verify that identity, posts, badges, staff status, and memberships remain; password, email-link, social, SSO, passkey, and existing sessions cannot access it; a current group member receives writer access and an owner receives manager access. Revert it and verify old credentials are not restored.

### Implementation for User Story 1

- [X] T005 [P] [US1] Implement transactional conversion and reversion services with eligibility, feature-enabled, group/account uniqueness, and concurrent site-limit checks; clear usable credentials and second factors, replace email with the group incoming address or no-reply address, revoke sessions and credentials, and preserve the existing User in app/services/team_accounts/conversion.rb and app/services/team_accounts/reversion.rb
- [X] T006 [P] [US1] Enforce the persistent team-account direct-login denial for password, email-link, social, SSO, passkey, and current-user resolution paths, including when the feature setting is disabled, in app/controllers/session_controller.rb, app/controllers/email_controller.rb, app/controllers/users/omniauth_callbacks_controller.rb, lib/auth/default_current_user_provider.rb, and app/models/user.rb
- [X] T007 [US1] Add admin convert and revert endpoints, response serialization, and validation/conflict responses in config/routes.rb, app/controllers/admin/team_accounts_controller.rb, and app/serializers/team_account_serializer.rb; invoke the lifecycle services from T005
- [X] T008 [US1] Add the admin team-account management UI for selecting an account, existing group, and categories, and for reverting a team account, in frontend/discourse/app/components/admin-team-accounts.gjs and frontend/discourse/app/templates/admin/team-accounts.gjs
- [X] T009 [US1] Record conversion and reversion actor, target account, group, and action details through staff action history in app/services/team_accounts/conversion.rb, app/services/team_accounts/reversion.rb, and app/models/user_history.rb

**Checkpoint**: Admins can convert and revert accounts; team status continues to block direct login independently of feature enablement.

---

## Phase 4: User Story 2 - Post and edit as the team (Priority: P1)

**Goal**: Let current writers and managers author and edit as the team while applying the team's permissions and keeping individual attribution private.

**Independent Test**: As a current group member, create a topic or reply as the team in a configured category, then edit a team-authored post. Verify the public author and accounting are the team, the individual actor is retained, team choices are absent for unauthorized users and categories, and post, revision, event, and integration responses hide attribution from viewers who cannot see group members.

### Implementation for User Story 2

- [X] T010 [P] [US2] Create the append-only TeamPostAttribution schema and model with its event uniqueness/retry behavior in db/migrate/20261222000002_create_team_post_attributions.rb and app/models/team_post_attribution.rb; follow data-model.md for TeamPostAttribution.id, TeamPostAttribution.team_account_id, TeamPostAttribution.post_id, TeamPostAttribution.actor_user_id, TeamPostAttribution.event_type, TeamPostAttribution.post_revision_id, and TeamPostAttribution.created_at
- [X] T011 [P] [US2] Extend shared create and update authorization to resolve the effective team author, validate current role/category/team eligibility, and account permissions, limits, counts, slow mode, and notifications as the team in app/controllers/posts_controller.rb, lib/new_post_manager.rb, and lib/post_creator.rb
- [X] T012 [US2] Persist a private created attribution for every accepted team post, including the authenticated actor and team account, in lib/post_creator.rb and app/models/team_post_attribution.rb; use the TeamPostAttribution fields defined in data-model.md
- [X] T013 [US2] Persist a private edited attribution for each accepted team post edit and associate it with the resulting revision in lib/post_revisor.rb; create the record using the TeamPostAttribution fields defined in data-model.md
- [X] T014 [P] [US2] Serialize writer attribution only for viewers allowed to see group members across post, revision, event, and webhook payloads in app/serializers/post_serializer.rb, app/serializers/post_revision_serializer.rb, and app/serializers/post_event_serializer.rb
- [X] T015 [P] [US2] Add the category-aware available-team endpoint and serializer, rechecking current writer/manager role and feature enablement, in config/routes.rb, app/controllers/team_accounts_controller.rb, and app/serializers/team_account_serializer.rb
- [X] T016 [US2] Add a composer author selector that shows the chosen team's identity and remembers the last author per topic in frontend/discourse/app/components/composer-container.gjs, frontend/discourse/app/components/composer-user-selector.gjs, and frontend/discourse/app/models/composer.ts
- [X] T017 [US2] Route supported integration team writes, including MCP topic writes, through the shared authorization and effective-author policy without accepting client-supplied actor identity in lib/discourse_mcp/tools/topic_writes.rb and lib/post_creator.rb

**Checkpoint**: Web, REST, and supported integration posting use the same server authorization; edits remain allowed outside configured categories under normal team edit rules.

---

## Phase 5: User Story 3 - Manage the team account and its inbox (Priority: P2)

**Goal**: Let current managers work as the team and return to their own account, while current team members share access to team notifications.

**Independent Test**: As a manager, switch to the team, change an account preference, inspect session history, and return; as a writer, view and mark a team notification read. Verify writers cannot switch, removed members lose feed access, unread counts update, and email goes only to the group's incoming address.

### Implementation for User Story 3

- [X] T018 [P] [US3] Implement manager-only switch and return endpoints that retain the manager as session owner/actor, revalidate current ownership, preserve ordinary expiry/remember-me behavior, and identify the manager in session history in config/routes.rb, app/controllers/team_account_sessions_controller.rb, app/models/user_auth_token.rb, and lib/auth/default_current_user_provider.rb
- [X] T019 [US3] Add the persistent switched-account indicator and manager return action for web clients in frontend/discourse/app/components/header/user-menu-wrapper.gjs and frontend/discourse/app/components/team-account-session-banner.gjs
- [X] T020 [P] [US3] Extend notification feed and unread-count queries to include notifications from each currently linked team, rechecking current membership on each request, in app/queries/notification/feed.rb, app/controllers/notifications_controller.rb, and app/serializers/notification_serializer.rb
- [X] T021 [US3] Route team notification mark-read operations to the team's shared notification state after current membership authorization in app/controllers/notifications_controller.rb and app/models/notification.rb
- [X] T022 [P] [US3] Deliver team notification email only to the linked group's configured incoming email, with no personal-address fallback, in app/mailers/notification_mailer.rb and app/services/team_accounts/notification_delivery.rb

**Checkpoint**: Managers can switch safely; current team members see and share the team's notification state.

---

## Phase 6: User Story 4 - Review posts before they go public (Priority: P2)

**Goal**: Queue new writer posts for review when configured, publish manager posts directly, and publish approved posts under the team identity.

**Independent Test**: Enable review, submit as a writer and verify the submission stays unpublished, then approve and reject queued posts as a manager or staff member. Verify manager posts publish directly and edits to published posts never enter review.

**Dependencies**: Requires the shared team posting and effective-author path from User Story 2 (T011).

### Implementation for User Story 4

- [X] T023 [P] [US4] Route only new writer-created team topics and replies with review enabled through ReviewableQueuedPost, retaining the team and writer context until moderation, in lib/new_post_manager.rb and app/models/reviewable_queued_post.rb
- [X] T024 [US4] Publish approved queued team posts as the team at approval time, persist their initial attribution at approval, and ensure rejection leaves no published post in app/models/reviewable_queued_post.rb, lib/post_creator.rb, and app/models/team_post_attribution.rb
- [X] T025 [P] [US4] Add manager/staff configuration endpoints and controls for team categories and review_required, applying changes to subsequent submissions in config/routes.rb, app/controllers/team_accounts_controller.rb, app/services/team_accounts/configuration.rb, frontend/discourse/app/components/admin-team-accounts.gjs, and frontend/discourse/app/templates/admin/team-accounts.gjs
- [X] T026 [US4] Record review-setting changes with acting staff user, target team user, and updated value in app/services/team_accounts/configuration.rb and app/models/user_history.rb

**Checkpoint**: Writer submissions respect the review setting; manager submissions and published-post edits remain direct.

---

## Phase 7: User Story 5 - View team staffing and authorship (Priority: P3)

**Goal**: Provide a Team page and recent team activity while enforcing the linked group's member-list visibility policy.

**Independent Test**: View a team post and Team page as a member-list viewer and as an unrelated viewer. The eligible viewer sees permitted staffing and writer attribution; the unrelated viewer sees no private roster or writer identity, while public posts remain authored by the team.

**Dependencies**: Requires TeamPostAttribution and privacy-filtered attribution from User Story 2 (T010, T012-T014).

### Implementation for User Story 5

- [X] T027 [P] [US5] Add the group Team-page endpoint and serializer for eligible roster, categories, review setting, and recent team posts with writers, omitting private fields when Guardian denies member-list visibility, in config/routes.rb, app/controllers/groups_controller.rb, and app/serializers/group_serializer.rb
- [X] T028 [P] [US5] Add the group Team-page route and UI for staffing, configured categories, review setting, and recent team posts in frontend/discourse/app/routes/group/team.js, frontend/discourse/app/templates/group/team.gjs, and frontend/discourse/app/components/group-team-page.gjs
- [X] T029 [US5] Add a Team-page link in the group navigation only when the team page is available to the current viewer in frontend/discourse/app/templates/group.gjs and frontend/discourse/app/components/group/team-page-link.gjs

**Checkpoint**: Team staffing and internal writer details follow group member-list visibility across the endpoint and page.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Align the shipped shared contract and validation guide with the implementation.

- [X] T030 [P] Update the implemented routes, request/response fields, authorization rules, and error semantics in specs/001-team-accounts/contracts/team-accounts-api.md
- [X] T031 [P] Update the focused validation commands and scenarios for the implemented feature paths in specs/001-team-accounts/quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- Setup (Phase 1) has no prerequisites.
- Foundational (Phase 2) depends on the site settings task and blocks all user stories.
- User Stories 1, 2, and 3 can begin after Foundation. User Story 2 can use seeded team records and does not require the admin conversion UI from User Story 1.
- User Story 4 depends on the shared posting path in User Story 2 (T011).
- User Story 5 depends on attribution persistence and privacy serialization in User Story 2 (T010, T012-T014).
- Polish depends on the stories being implemented and the final contract behavior being known.

### User Story Dependencies

- User Story 1 (P1): Starts after Foundation; no dependency on another story.
- User Story 2 (P1): Starts after Foundation; no dependency on the conversion UI/service because fixtures can provide a TeamAccount.
- User Story 3 (P2): Starts after Foundation; can be implemented with a seeded TeamAccount and group.
- User Story 4 (P2): Depends on User Story 2's effective-author post path.
- User Story 5 (P3): Depends on User Story 2's persisted attribution and privacy-filtered serialization.
- User Story 1 and User Story 2 are the MVP scope; complete User Story 1 first for account lifecycle and User Story 2 for the core team-authoring value.

### Within Each User Story

- Complete schema/model prerequisites before consuming their records.
- Implement server authorization before exposing client actions.
- Complete shared posting before queueing writer posts for review.
- Persist attribution before rendering attribution in post history or the Team page.
- Keep story completion checkpoints independently verifiable using the criteria above.

### Parallel Opportunities

- Setup T001 and the initial TeamAccount schema T002 touch separate files and can proceed in parallel; complete both before T003.
- After Foundation, User Stories 1, 2, and 3 can proceed in parallel.
- Within User Story 1, T005 and T006 can proceed in parallel; T009 can proceed alongside T007 once conversion/reversion services exist.
- Within User Story 2, T010, T011, and T015 can start in parallel after Foundation. T012 and T013 can proceed in parallel after T010 and T011. T014 can proceed alongside those persistence tasks after T010. T017 follows T011; T016 follows T015.
- Within User Story 3, T018, T020, and T022 can proceed in parallel. T019 follows T018; T021 follows T020.
- Within User Story 4, T023 and T025 can proceed in parallel after T011; T024 follows T023, and T026 follows T025.
- Within User Story 5, T027 and T028 can proceed in parallel after the User Story 2 dependencies; T029 can proceed with either if implemented in a separate group-navigation file.
- T030 and T031 can proceed in parallel after feature behavior and paths stabilize.

## Parallel Example: User Story 1

- T005: Conversion and reversion services in app/services/team_accounts/conversion.rb and app/services/team_accounts/reversion.rb
- T006: Direct-login denials in session, email, OmniAuth, current-user, and User authentication paths
- T009: Staff history for conversion/reversion in app/services/team_accounts and app/models/user_history.rb (after T005 exists)

## Parallel Example: User Story 2

- T010: TeamPostAttribution schema and model in db/migrate/20261222000002_create_team_post_attributions.rb and app/models/team_post_attribution.rb
- T011: Effective team author and shared post policy in app/controllers/posts_controller.rb, lib/new_post_manager.rb, and lib/post_creator.rb
- T015: Available teams endpoint in config/routes.rb, app/controllers/team_accounts_controller.rb, and app/serializers/team_account_serializer.rb
- Then T012 and T013 can implement creation and edit attribution in parallel.

## Parallel Example: User Story 3

- T018: Manager switch/return session behavior in config/routes.rb and app/controllers/team_account_sessions_controller.rb
- T020: Team notifications feed and unread count in app/queries/notification/feed.rb and app/controllers/notifications_controller.rb
- T022: Team notification email delivery in app/mailers/notification_mailer.rb and app/services/team_accounts/notification_delivery.rb

## Parallel Example: User Story 4

- T023: Writer review queue path in lib/new_post_manager.rb and app/models/reviewable_queued_post.rb
- T025: Manager/staff review and category configuration in app/services/team_accounts/configuration.rb and frontend/discourse/app/components/admin-team-accounts.gjs

## Parallel Example: User Story 5

- T027: Visibility-aware Team page endpoint in app/controllers/groups_controller.rb and app/serializers/group_serializer.rb
- T028: Team page route and UI in frontend/discourse/app/routes/group/team.js and frontend/discourse/app/templates/group/team.gjs

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup and Phase 2: Foundational.
2. Complete User Story 1 to enable secure account conversion and group-based roles.
3. Complete User Story 2 to deliver team posting and editing.
4. Verify each story against its independent test criteria before expanding scope.

### Incremental Delivery

1. Add User Story 1 for conversion, reversion, and direct-login denial.
2. Add User Story 2 for team-authored posts and edits.
3. Add User Story 3 for switching and shared notifications.
4. Add User Story 4 for pre-publication review.
5. Add User Story 5 for the visibility-aware Team page and attribution details.

### Parallel Team Strategy

1. Complete Setup and Foundation.
2. Assign User Stories 1, 2, and 3 to separate implementation tracks.
3. Start User Story 4 after the shared posting path is ready.
4. Start User Story 5 after attribution persistence and privacy serialization are ready.

