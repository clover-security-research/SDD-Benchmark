# Tasks: Team Accounts

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart.md](quickstart.md). Paths start at repository root. [P] marks independent work within the indicated batch. Apply contract authentication, CSRF, scopes, status codes and localized errors throughout. Pair serializer changes with matching Fields and type tests in the same change. Use translated sentence-case UI Kit controls, FormKit forms and BEM styles.

## Phase 1: Setup

- [ ] T001 Prepare isolated development and test databases, Redis, supported toolchains and delivery sinks following specs/001-team-accounts/quickstart.md and record baseline posting suite results there.
- [X] T002 Create reusable actor, moderator history, category, closed topic and large group contexts in spec/support/team_accounts.rb using existing fabricators.

## Phase 2: Foundational prerequisites

Complete before any story. Keep conversion unavailable until every node has the authentication guards.

- [X] T003 [P] Define automatic and explicit release options and the cap in config/site_settings.yml with descriptions in config/locales/server.en.yml and resolved client state in lib/site_setting_extension.rb per research.md.
- [X] T004 [P] Create additive schema, references and indexes in db/migrate/20261223000100_create_team_accounts.rb per data-model.md `TeamAccount.id`, `TeamAccount.user_id`, `TeamAccount.group_id`, `TeamAccount.review_required`, `TeamAccount.created_by_id`, `TeamAccount.created_at`, `TeamAccount.reverted_at`, `TeamAccount.reverted_by_id`, `TeamAccount.lock_version` and `TeamAccountCategory.team_account_id`, `TeamAccountCategory.category_id`.
- [X] T005 Implement period associations, category validation, deletion protection and fail-closed category removal in app/models/team_account.rb, app/models/team_account_category.rb, app/models/group.rb and app/models/user.rb following T004.
- [X] T006 [P] Implement live role, pause, visibility, administrative and management policies in lib/guardian/team_account_guardian.rb and include in lib/guardian.rb per data-model.md `GroupUser.group_id`, `GroupUser.user_id`, `GroupUser.owner`.
- [X] T007 [P] Separate authenticated actor from effective user in lib/auth/default_current_user_provider.rb and register individual integration scopes in app/models/api_key_scope.rb for contracts/interfaces.md, denying unbound team identities and client-supplied actors.
- [X] T008 Serialize role-sensitive writes with membership changes and recheck authority under lock in app/services/team_accounts/authorize.rb and app/models/group_user.rb including bulk changes.

## Phase 3: US1 — Retire the shared password (P1, MVP)

Convert and revert safely. Independently verify a populated moderator retains FR-03 attributes, prior access fails, roster changes update choices and only fresh-address recovery works.

### Tests

- [ ] T009 [P] [US1] Cover admin POST/DELETE, choices GET, scopes, disabled reversion, stale membership and every login path in spec/requests/team_accounts_spec.rb including release overrides and cap reductions.
- [X] T010 [P] [US1] Race last-slot and same-group conversions on separate connections and force rollback for inline creation in spec/services/team_accounts/convert_spec.rb verifying losing credentials remain intact.
- [ ] T011 [P] [US1] Exercise disclosures, identity comparison, join/remove and reversion in spec/system/team_accounts_spec.rb.

### Implementation

- [X] T012 [US1] Guard credential issuance, linking and resolution in app/services/team_accounts/login_policy.rb, app/controllers/session_controller.rb, app/controllers/users_controller.rb and lib/auth/default_current_user_provider.rb across all plan §1 paths including switched and paused states and post-reversion recovery.
- [X] T013 [US1] Implement transactional conversion in app/services/team_accounts/convert.rb with site advisory then user/group locks, confirmation, cap and link rechecks, existing or inline group, categories, research email selection, credential purge, pending grant and session revocation, staff log and post-commit cache eviction and disconnect.
- [X] T014 [US1] Implement pause and version-safe reversion in app/services/team_accounts/revert.rb and app/services/team_accounts/pause.rb preserving history, logging actor and enforcing fresh placeholder, admin address replacement and reset. Recheck eligibility on resume.
- [X] T015 [US1] Audit manual, bulk and automatic member and owner changes through existing group history in app/models/group.rb and app/models/group_user.rb without changing enrollment controls.
- [X] T016 [US1] Expose admin conversion and reversion plus live choices GET in config/routes.rb, app/controllers/admin/users_controller.rb and app/controllers/team_accounts_controller.rb with minimal capability data and actual topic category resolution.
- [X] T017 [P] [US1] Build confirmed conversion, suggested group name, FR-05 and contract disclosures, reversion and recovery controls in frontend/discourse/admin/templates/admin-user.gjs and frontend/discourse/admin/components/team-account.gjs.
- [X] T018 [P] [US1] Refresh personal membership choices on load and invalidate stale selections in frontend/discourse/app/services/team-accounts.js with Team Accounts coverage in frontend/discourse/tests/unit/services/team-accounts-test.js.

## Phase 4: US2 — Answer as one team (P1)

Publish and edit under team rules. Independently verify two writers can answer a restricted announcement and edit a moved legacy FAQ while unauthorized readers see only team authorship.

### Tests

- [ ] T019 [P] [US2] Cover scoped choices, POST and source GET/edit PUT, visible targets, stale selections, shared limits, PM isolation and attribution omissions in spec/requests/team_posts_spec.rb.
- [ ] T020 [P] [US2] Exercise Me, avatar, team-only reply, draft retention and latest source in frontend/discourse/tests/acceptance/team-accounts-composer-test.js.
- [ ] T021 [P] [US2] Check immutable writer, revision credit, locks, conflicts, expiry, grace folding and legacy posts in spec/services/team_accounts/publish_spec.rb.

### Implementation

- [X] T022 [US2] Create indexed credit tables and models in db/migrate/20261223000200_create_team_credits.rb, app/models/team_contribution.rb and app/models/team_revision_credit.rb per data-model.md `TeamContribution.post_id`, `TeamContribution.team_account_id`, `TeamContribution.writer_id`, `TeamContribution.published_at`, `TeamContribution.reviewable_id` and `TeamRevisionCredit.post_revision_id`, `TeamRevisionCredit.team_account_id`, `TeamRevisionCredit.editor_id`.
- [X] T023 [US2] Resolve personal visibility and team permissions in app/services/team_accounts/publish.rb and lib/new_post_manager.rb enforcing exact categories for creation, shared slow mode and limits, leaving personal requests unchanged.
- [X] T024 [US2] Persist writer before delivery in lib/post_creator.rb with team counts, sender and author. Preserve team last editor and revision identity and capture actual editor on revision creation in lib/post_revisor.rb.
- [X] T025 [US2] Wire scoped create, current source and edit in app/controllers/posts_controller.rb and app/controllers/team_accounts_controller.rb including eligible moved and old posts, normal edit checks and stale rejection.
- [X] T026 [US2] Batch current-period group, roster and content checks in app/services/team_accounts/attribution.rb and filter writer and editor fields including API scope in app/serializers/post_serializer.rb and app/serializers/post_revision_serializer.rb. Update frontend/discourse/app/models/post.ts and frontend/discourse/type-tests/models/post-test.ts.
- [X] T027 [P] [US2] Add topic/reply and Edit entry points, selector, avatar, per-person/topic choice memory, context refresh, fresh source and explicit reselection preserving drafts in frontend/discourse/app/services/composer.js and frontend/discourse/app/components/team-author.gjs.
- [X] T028 [P] [US2] Render optional written-by avatar and editor in frontend/discourse/app/components/post.gjs and frontend/discourse/app/components/team-credit.gjs and integrate with revision history without shared cooked markup.

## Phase 5: US3 — Review outgoing posts (P1)

Gate writer publication. Independently queue a topic and reply, turn review off, approve one twice concurrently and reject the other. Expect one correctly credited publication at decision time.

### Tests

- [ ] T029 [P] [US3] Exercise group GET/PUT version and role checks, pending 202, queue visibility and perform actions in spec/requests/team_reviews_spec.rb including direct manager posts and immediate edits.
- [ ] T030 [P] [US3] Verify no pending public effects, concurrent decisions, departed writer, permission failure, pause and cancellation in spec/services/team_accounts/decide_spec.rb.

### Implementation

- [X] T031 [US3] Implement indexed private snapshots in db/migrate/20261223000300_index_team_reviews.rb and app/models/reviewable_team_post.rb per data-model.md `ReviewableTeamPost.status`, `ReviewableTeamPost.created_by_id`, `ReviewableTeamPost.created_at`, `ReviewableTeamPost.category_id`, `ReviewableTeamPost.payload`, `ReviewableTeamPost.payload.team_account_id`, `ReviewableTeamPost.payload.topic_id`, `ReviewableTeamPost.payload.title`, `ReviewableTeamPost.payload.raw`, `ReviewableTeamPost.payload.tags` and validated creation options in ReviewableTeamPost.payload.
- [X] T032 [US3] Implement manager/staff versioned category and review updates with staff history in app/services/team_accounts/update_settings.rb and GET/PUT in config/routes.rb and app/controllers/groups_controller.rb separating settings access from roster visibility.
- [X] T033 [US3] Queue before writes in lib/new_post_manager.rb, restrict lists in app/models/reviewable.rb and return private receipts through app/controllers/posts_controller.rb.
- [X] T034 [US3] Lock team then item, authorize actions separately, record decision history, revalidate and atomically publish via T023 bypassing only team review in app/services/team_accounts/decide.rb. Keep failures pending, restrict result references and cancel pending on reversion in app/services/team_accounts/revert.rb.
- [X] T035 [P] [US3] Register group Team tab in frontend/discourse/app/templates/group.gjs and frontend/discourse/app/templates/group/team.gjs with gated roles, categories and review controls.
- [X] T036 [P] [US3] Show private pending receipt and queue decisions in frontend/discourse/app/controllers/composer.js and frontend/discourse/app/components/reviewable/team-post.gjs with Team Accounts acceptance coverage in frontend/discourse/tests/acceptance/team-accounts-review-test.js.

## Phase 6: US4 — Work the team inbox (P1)

Provide owner-only device switching. Independently repeat PM reply, preference and avatar changes, alert and return on web and Hub. Demotion must stop access while retaining writer rights.

### Tests

- [ ] T037 [P] [US4] Cover session POST/DELETE, writer denial, nested switching, expiry, rotation, logout, return and demotion during writes in spec/requests/team_sessions_spec.rb.
- [ ] T038 [P] [US4] Exercise both Hub grants, pending approvals, undo_revoke and push after revocation in spec/services/team_accounts/device_spec.rb.

### Implementation

- [X] T039 [US4] Create bindings and lifecycle indexes in db/migrate/20261223000400_create_team_accesses.rb and app/models/team_access.rb per data-model.md `TeamAccess.team_account_id`, `TeamAccess.manager_id`, `TeamAccess.user_auth_token_id`, `TeamAccess.user_api_key_id`, `TeamAccess.created_at`, `TeamAccess.ended_at`.
- [X] T040 [US4] Bind completed individual authentication in app/services/team_accounts/switch.rb and resolve live owner, principal state and period per request in lib/auth/default_current_user_provider.rb preserving session lifetime, renewal, remember-me and ordinary impersonation and anonymous behavior.
- [X] T041 [US4] End bindings on role loss, bulk removal, pause, reversion, logout, expiry and device revoke in app/models/team_access.rb, app/models/group_user.rb, app/models/user_auth_token.rb and app/models/team_account.rb. Identify manager in device list and prevent revival on rejoin.
- [X] T042 [US4] Bind Hub grants in app/controllers/user_api_keys_controller.rb and app/services/user_api_key/device_auth/key_creator.rb, prevent stale restoration in app/models/user_api_key.rb and reauthorize each push in app/services/hub_push_notification_pusher.rb.
- [X] T043 [US4] Expose device-local switch and return in config/routes.rb and app/controllers/session_controller.rb including return after demotion. Apply team capabilities to inbox and settings and carry manager credit through switched PM and public writes in app/services/team_accounts/publish.rb retaining public category checks.
- [X] T044 [US4] Integrate owner menu, persistent mobile and desktop identity and return, Sessions attribution and cache clearing on return or revocation in frontend/discourse/app/templates/application.gjs and frontend/discourse/app/services/team-accounts.js with frontend/discourse/tests/acceptance/team-accounts-switch-test.js.

## Phase 7: US5 — Coordinate responses (P2)

Share team read state and authorized activity. Independently compare two members before and after reading a mention, verify personal state stays intact and compare group credit against the post under both roster policies.

### Tests

- [ ] T045 [P] [US5] Cover cursor GET, idempotent read PUT, concurrent readers, PM previews versus opening, group activity visibility and delivery-time mail routing in spec/requests/team_notifications_spec.rb.
- [ ] T046 [P] [US5] Check create/edit webhook subscriptions, scopes, bound viewer, retry omissions, relinking and anonymization in spec/models/team_web_hook_spec.rb.
- [X] T047 [P] [US5] Verify quickstart step 7 weekly totals, shares, median and empty samples in spec/models/team_reports_spec.rb.

### Implementation

- [X] T048 [US5] Implement indexed member pagination, normal previews, combined totals and conditional read updates in app/services/team_accounts/notifications.rb per data-model.md `Notification.user_id`, `Notification.read`, `Notification.notification_type`, `Notification.data`, `Notification.created_at`.
- [X] T049 [US5] Expose notification routes in config/routes.rb and app/controllers/team_accounts_controller.rb with target access checked separately on open. Publish data-free MessageBus invalidations from app/models/notification.rb.
- [X] T050 [P] [US5] Build member Team menu, combined badge and authorized refetch in frontend/discourse/app/components/team-notifications.gjs and frontend/discourse/app/services/team-accounts.js with frontend/discourse/tests/acceptance/team-accounts-notifications-test.js.
- [X] T051 [P] [US5] Resolve current group incoming address at send time and suppress missing or fallback destinations in app/jobs/regular/user_email.rb.
- [X] T052 [P] [US5] Paginate visible recent posts with T026 credit checks in app/controllers/groups_controller.rb and frontend/discourse/app/templates/group/team.gjs. Suppress unavailable identities while preserving aggregates in app/services/team_accounts/attribution.rb.
- [X] T053 [P] [US5] Filter post_created and post_edited payloads separately on every attempt in app/models/web_hook.rb and app/jobs/regular/emit_web_hook.rb per contracts/interfaces.md including revision-only editor and ordinary unbound payloads.
- [X] T054 [P] [US5] Register staff reports in app/models/report.rb and app/models/concerns/reports/team_accounts.rb implementing plan §4 UTC Monday publication totals, writer bucket shares, review share and approval median with empty handling.

## Phase 8: Polish & cross-cutting concerns

- [ ] T055 Audit responsive layouts, keyboard navigation and translated disclosures and errors in app/assets/stylesheets/common/team-accounts.scss, config/locales/client.en.yml and config/locales/server.en.yml.
- [X] T056 Compare one versus many authors and 140-member query counts in spec/system/team_accounts_spec.rb and verify no copied notifications or manual enrollment.
- [ ] T057 Run focused and added suites, posting regressions, QUnit Team Accounts modules, type checks and bin/lint --fix on changed files. Record results and staged guard-first deployment, pause and rollback checks in specs/001-team-accounts/quickstart.md.
- [X] T058 Track real-device trials and four-partner SC-03–05 exercises separately from local checks in specs/001-team-accounts/quickstart.md and schedule July 1 survey and matching half-year ticket comparison against SC-01–02.

## Dependencies & execution order

Setup → foundation → US1 → US2 → {US3, US4, US5} → polish. US3 supplies review samples for final US5 report validation. Use fixtures for independent reporting checks. Integrate US3 and US4 lifecycle hooks before final pause/revert trials. Serialize shared routes, locale, composer and service edits across branches. Write listed tests first and verify failure before implementation. Run each story’s independent check before progressing.

## Parallel examples

- US1 can start T009 and T010 together after prerequisites.
- US2 can start T019 and T020 together after prerequisites.
- US3 can start T029 and T030 together after prerequisites.
- US4 can start T037 and T038 together after prerequisites.
- US5 can start T045 and T046 together after prerequisites.

## Implementation strategy

Validate US1 as an isolated lifecycle MVP with test accounts. Add US2 for daily publishing, then integrate review and switching before partner rollout. Add coordination and reports incrementally. Run the full quickstart before enabling partner access. Native Hub presentation and partner outcome data require external validation.

