---
description: "Implementation tasks for Team Accounts"
---

# Tasks: Team Accounts

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [storage model](data-model.md), [interface contract](contracts/team-accounts.md) and [acceptance run](quickstart.md).

Paths are repository-relative. Each story starts with coverage for its acceptance scenarios. Write those checks first and confirm they fail for the expected reason. Use the contract for response bodies, status codes, authentication and visibility. Keep serialized model Fields and their type tests in sync in the same change. Use the applicable authoring skills listed in AGENTS.md.

## Phase 1 — Setup

- [X] T001 Prepare the disposable site, test database, mail capture and baseline moderator, group, historical post and active session described in specs/001-team-accounts/quickstart.md. Verify the baseline can be reproduced before changing the schema.

## Phase 2 — Foundation

- [X] T002 [P] Add the beta availability switch and site cap with translated descriptions in config/site_settings.yml and config/locales/server.en.yml per data-model.md (Audit and configuration, availability and nonnegative cap). Default beta off and cap to ten. Expose only settings needed by clients.
- [X] T003 [P] Create db/migrate/20261223000001_create_team_accounts.rb and models app/models/team_account.rb and app/models/team_account_category.rb. Implement data-model.md fields TeamAccount.id, TeamAccount.user_id, TeamAccount.group_id, TeamAccount.review_required, TeamAccount.created_at, TeamAccount.retired_at, TeamAccountCategory.team_account_id and TeamAccountCategory.category_id, including active uniqueness, foreign keys and retired-principal deletion behavior.
- [X] T004 Implement shared predicates in lib/guardian/team_account_guardian.rb and include them in lib/guardian.rb. Derive current roles from data-model.md fields GroupUser.group_id, GroupUser.user_id and GroupUser.owner. Separate recovery, eligibility, membership, ownership, staff settings access and credit visibility. Respect disabled state and preserve group admission and owner appointment rules.

## Phase 3 — US1 Retire the shared password (P1, MVP)

**Independent check** — Convert a signed-in moderator, confirm historical presentation and loss of direct access, reload after domain admission and owner changes, then revert and establish a password at the new address.

- [X] T005 [P] [US1] Cover admin browser/API lifecycle contracts in spec/requests/admin/team_accounts_controller_spec.rb, including unauthorized callers, cap races, duplicate links, email collisions, atomic failure, disabled recovery and single reset delivery.
- [X] T006 [P] [US1] Cover credential issuance, revocation and reversion in spec/requests/team_account_authentication_spec.rb. Exercise all direct sign-in paths, existing grants and unbound API identity selection, including while disabled.
- [X] T007 [P] [US1] Cover the admin form, preserved profile and live group roles after reload in frontend/discourse/tests/acceptance/admin-team-account-test.js.
- [X] T008 [US1] Implement app/services/team_account/convert.rb using a site transaction lock shared with reversion. Validate eligibility (exclude system/anonymous users and automatic groups), availability, cap and one existing or new group; set categories atomically. Select first validated incoming alias or unique reserved placeholder. Preserve user and group history and profile, remove login aliases, password, second factors and passkeys, invalidate outstanding login/reset grants, sessions, connected keys and push subscriptions atomically. Log actor and target through StaffActionLogger.
- [X] T009 [US1] Implement app/services/team_account/revert.rb under the same lock. Require a unique new email, retire the link permanently, end all delegation, log the admin action and schedule one reset after commit. Guard active principal deletion in app/models/user.rb and app/models/group.rb.
- [X] T010 [US1] Block team password, email-link, social, passkey and DiscourseConnect sign-in before identity mutation and at final login in app/controllers/session_controller.rb and provider entry points. Reject direct team identity selection in lib/auth/default_current_user_provider.rb independently of rollout state.
- [X] T011 [US1] Wire POST/DELETE admin lifecycle routes in config/routes.rb to app/controllers/admin/team_accounts_controller.rb. Apply admin checks and strong parameters, map service outcomes to the contract, and return link/group on creation.
- [X] T012 [US1] Register the admin user subpage in frontend/discourse/admin/routes/admin-route-map.js and frontend/discourse/admin/templates/admin-user.gjs. Build the localized FormKit confirmation and recovery forms in frontend/discourse/admin/templates/admin-user-team-account.gjs with suggested group name, existing-group choice, categories and reset address.
- [X] T013 [US1] Project eligible identities, roles and category IDs from app/serializers/current_user_serializer.rb; update frontend/discourse/app/models/user.ts and frontend/discourse/type-tests/models/user-test.ts. Link to existing group staffing controls in frontend/discourse/app/templates/group.gjs and confirm domain joins, promotion, demotion and removal update available controls on reload and preserve GroupHistory.

## Phase 4 — US2 Answer and maintain an official answer (P1)

**Independent check** — Two members create a topic, reply to a team-accessible closed topic and edit the moved reply after its writer leaves. Compare team and Me permissions, source access, edit locks and immutable credit.

- [X] T014 [P] [US2] Cover authenticated create, raw and update contracts in spec/requests/team_posts_spec.rb, including API retries after removal, other categories, personal vs team limits, PM denial, historical posts, locks, grace edits and revision authorship.
- [X] T015 [P] [US2] Cover picker, avatar, remembered choice and delegated source/edit controls in frontend/discourse/tests/acceptance/team-composer-test.js.
- [X] T016 [US2] Add db/migrate/20261223000002_add_team_post_credit.rb and associations in app/models/post.rb and app/models/post_revision.rb per data-model.md fields Post.team_account_id, Post.actual_writer_id and PostRevision.actual_editor_id. Use large-table indexing conventions; preserve historical rows and omit deleted writers.
- [X] T017 [US2] Resolve personal actor and live team in app/controllers/posts_controller.rb before API memoization; partition retry cache by person and link. Allowlist delegated create inputs, reject delegated PM creation and pass team identity through lib/new_post_manager.rb and lib/post_creator.rb for destination permissions, slow mode, rate limits, counts and notifications. Store original credit transactionally before events; keep internal IDs out of unscoped payloads.
- [X] T018 [US2] Authorize raw source and allowlisted updates against current role, matching team author and team edit policy in app/controllers/posts_controller.rb. Apply native grace, lock and window rules in lib/post_revisor.rb, retaining original writer and recording the actual editor only on resulting revisions.
- [X] T019 [US2] Implement localized author selection and avatar in frontend/discourse/app/components/team-author-picker.gjs and integrate into the composer and frontend/discourse/app/models/composer.ts. Filter by category on changes, default new topics to Me, remember eligible choice per person/topic, send link on create/raw/update and expose authorized editing on historical and moved posts even outside picker categories.

## Phase 5 — US3 Review a proposed publication (P1)

**Independent check** — Queue a writer topic and reply. Race two approvals for one, reject the other and verify publication time and original credit. Managers publish and writers edit published posts immediately under normal site moderation.

- [X] T020 [P] [US3] Cover group settings and review queue list/detail/actions contracts in spec/requests/team_reviews_spec.rb, including unrelated managers, concurrent decisions, rollback, stale permissions and retired links.
- [X] T021 [P] [US3] Cover the Team settings form and manager approve/reject workflow in frontend/discourse/tests/acceptance/team-review-test.js.
- [X] T022 [US3] Implement app/models/reviewable_team_publication.rb and db/migrate/20261223000003_add_team_publication_review_data.rb using data-model.md (Team publication reviewable.link, original writer, validated topic/reply fields, submitted_at mapped to created_at, status, approved_at and published_post_id). Retain submission and approval history and enforce the unique publication reference.
- [X] T023 [US3] In lib/new_post_manager.rb enqueue new writer topics/replies when review is required, without creating public content. Preserve other moderation checks. In app/models/reviewable_team_publication.rb scope queue, detail and approve/reject to current managers of that link or staff. Lock decisions, recheck team posting permission, publish once at approval time with original credit even after writer departure, commit before side effects and leave failed approvals retryable. Reject pending items during app/services/team_account/revert.rb.
- [X] T024 [US3] Add group Team GET/PUT to config/routes.rb and app/controllers/groups_controller.rb with settings logic in app/services/team_account/update_settings.rb. Scope reads by group visibility, atomically replace categories, log review changes with actor and target and apply new settings to future submissions.
- [X] T025 [US3] Register the group Team route in frontend/discourse/app/routes/app-route-map.js and add localized settings and review controls in frontend/discourse/app/templates/group/team.gjs and the review queue UI. Offer settings to managers/staff and only approve/reject on team queue items.

## Phase 6 — US4 Work the team inbox (P1)

**Independent check** — On web and Hub, switch as an owner, answer a PM, change preferences, receive real team push and return to personal settings. Demote during a second shift and verify browser, device key and push access end.

- [X] T026 [P] [US4] Cover switch/return and both Hub key issuance paths in spec/requests/team_sessions_spec.rb, including writer denial, expiry, rotation, demotion/reappointment, disabled state and independent personal device registrations.
- [X] T027 [P] [US4] Exercise the web inbox shift, session list, persistent indicator and switch-back across navigation in spec/system/team_account_switch_spec.rb.
- [X] T028 [US4] Add db/migrate/20261223000004_bind_team_credentials.rb and model bindings per data-model.md (Delegation on UserAuthToken and UserApiKey: UserAuthToken effective team user, team link and actual manager; UserApiKey effective team user, team link and actual manager). Enforce paired references, preserve ordinary credentials, session expiry, remember-me and rotation in app/models/user_auth_token.rb and app/models/user_api_key.rb.
- [X] T029 [US4] Wire session POST/DELETE routes in config/routes.rb to app/controllers/session_controller.rb and app/services/team_account/switch.rb. Enter from an authenticated personal owner session, validate binding, feature and live authority on each request in lib/auth/default_current_user_provider.rb, restore only a valid personal session on return and preserve existing impersonation/anonymous behavior. Attribute switched posts, PMs and revisions to actual manager through lib/post_creator.rb and lib/post_revisor.rb.
- [X] T030 [US4] Bind both Hub key issuance flows from app/controllers/user_api_keys_controller.rb and device authorization to manager, team and client. Revoke affected grants and close subscriptions on ownership loss in app/models/group_user.rb; recheck before delivery in app/services/hub_push_notification_pusher.rb.
- [X] T031 [US4] Serialize actual manager for owner-visible sessions and switch/return capabilities in app/serializers/current_user_serializer.rb and session projections. Integrate owner menu entry, always-visible identity/return control and account-cache/subscription reset in frontend/discourse/app/templates/application.gjs and user menu, including mobile. Restore preferences on return.

## Phase 7 — US5 Coordinate the next response (P2)

**Independent check** — Compare two writers' menus after reading a mention and PM excerpt. Check personal state, PM access and group-only mail delivery. Vary member-list and post visibility independently on posts, Team page and events.

- [X] T032 [P] [US5] Cover team feed/read and group page contracts, query counts, scoped events and mail recipient resolution in spec/requests/team_activity_spec.rb, including multiple teams, a 140-member roster and growing post streams.
- [X] T033 [P] [US5] Cover shared read state, badge, excerpts and conditional writer avatars/roster in frontend/discourse/tests/acceptance/team-activity-test.js.
- [X] T034 [US5] Add team list/read routes in config/routes.rb and app/controllers/notifications_controller.rb. Use data-model.md fields Notification.user_id, Notification.read, Notification timestamp and payload. Page eligible recipients by creation time and id with opaque cursor, authorize each read and return 204. Refresh eligible clients with content-free hints; compute combined unread in app/serializers/current_user_serializer.rb.
- [X] T035 [US5] Add the localized Team menu feed in frontend/discourse/app/components/user-menu/team-notifications.gjs, wire badge, paging and shared read refresh into the personal menu. Render normal titles/excerpts and source team; keep team inbox navigation subject to manager switching.
- [X] T036 [US5] Resolve the group's first validated incoming address at send time in app/jobs/regular/user_email.rb for team notifications, suppress delivery when absent and preserve ordinary personal delivery.
- [X] T037 [US5] Project writer username/avatar in app/serializers/post_serializer.rb and paginated recent posts and roster in app/controllers/groups_controller.rb. Filter before pagination, preload group/writer/avatar inputs and require both post and member-list visibility for credit. Apply equivalent recipient checks for create/edit events in lib/post_creator.rb and lib/post_revisor.rb; omit credit on unscoped broadcasts.
- [X] T038 [US5] Render conditional credit on posts and recent entries, writers/managers, categories and review state in frontend/discourse/app/templates/group/team.gjs and the post UI. Update frontend/discourse/app/models/post.ts and frontend/discourse/type-tests/models/post-test.ts. Handle hidden rosters, deleted writers and uncredited historical posts.

## Phase 8 — Polish and cross-cutting concerns

- [X] T039 Implement site-local aggregates in app/models/concerns/reports/team_accounts.rb and verify against fixed records in spec/models/report_spec.rb. Report credited UTC weekly post volume, weekly post share by team distinct-original-writer bucket, active review fraction and median submission-to-approval interval for approvals within range. Represent empty denominators as no data.
- [ ] T040 Run changed RSpec, system, QUnit and model type suites, query-count checks at partner scale, and bin/lint --fix on changed files. Execute specs/001-team-accounts/quickstart.md including physical Hub push and disabled-site recovery; record outcomes and outstanding device or rollout checks there.
- [ ] T041 Stage the beta and GA setting defaults in config/site_settings.yml on their respective release dates (February 22 and April 5, 2027), retaining explicit overrides. Track partner acceptance, July 1 survey target and June ticket comparison in specs/001-team-accounts/quickstart.md per SC-001–004. Evaluate survey responses against 60% and June tickets against 93.

## Dependencies and execution order

Setup → foundation → US1. US2 builds on the live link and role projection; US3 builds on US2's credited publication path. US4 uses US1 credentials and US2 credit handling, independently of review. US5 completes the group page introduced by US3 and checks inbox boundaries against US4. All five feed final validation. Serialize edits to shared controllers, serializers, routes and publication files across branches.

## Parallel examples

| Story | Independent work after prerequisites |
|---|---|
| US1 | T005 lifecycle requests, T006 credential checks and T007 UI coverage |
| US2 | T014 posting API and T015 composer coverage |
| US3 | T020 review API and T021 reviewer workflow coverage |
| US4 | T026 credential contracts and T027 web shift coverage |
| US5 | T032 activity API and T033 menu and group UI coverage |

## Implementation strategy

Validate US1 as the lifecycle MVP with the beta setting off by default. Add US2 for delegated publishing, then validate review and manager shifts as separate increments. Add the coordination surfaces before running the whole quickstart and release acceptance checks. Keep dated rollout and outcome measurements open until their evidence is available.
