# Tasks: Team Accounts

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/team-accounts.md](contracts/team-accounts.md) and [quickstart.md](quickstart.md). Paths start at repository root. [P] marks independent work within the batches below. Use the contract's response bodies, status codes and error mapping throughout. Each story starts with its acceptance coverage.

## Phase 1 — Setup

- [ ] T001 Prepare the disposable environment and baseline personal posting flow using specs/001-team-accounts/quickstart.md before migrating.
- [ ] T002 [P] Define beta defaults for team_accounts_enabled and team_accounts_max in config/site_settings.yml and localize admin descriptions in config/locales/server.en.yml per FR-001.
- [ ] T003 [P] Build reusable moderator, owner, writer, restricted/public roster and scoped client fixtures in spec/support/team_accounts.rb using existing user and group fabricators.

## Phase 2 — Foundational prerequisites

- [ ] T004 Create additive interval and category tables with timestamps, references and live uniqueness in db/migrate/20261223000100_create_team_accounts.rb per data-model.md team_accounts.id, team_accounts.user_id, team_accounts.group_id, team_accounts.converted_by_id, team_accounts.review_required, team_accounts.created_at, team_accounts.reverted_at, team_accounts.reverted_by_id, team_account_categories.team_account_id and team_account_categories.category_id. Migrate development and test.
- [ ] T005 Implement active and historical associations, category selection validation and deleted-category filtering in app/models/team_account.rb and app/models/team_account_category.rb following data-model.md team_account_categories.category_id.
- [ ] T006 [P] Resolve live roles and separate personal viewer, effective team and configuration permissions in lib/guardian/team_account_guardian.rb wired into lib/guardian.rb per data-model.md GroupUser.user_id, GroupUser.group_id and GroupUser.owner. Preserve ordinary group rules and deny disabled delegation.
- [ ] T007 [P] Establish authenticated personal context in lib/auth/default_current_user_provider.rb and app/services/team_accounts/resolve_actor.rb with route scopes, applicable second factor and rejection of unattributed delegation or client-supplied credit and bypass flags.
- [ ] T008 Block active team authentication and credential changes even while disabled across app/controllers/session_controller.rb, app/controllers/users_controller.rb, app/controllers/users/omniauth_callbacks_controller.rb, app/models/discourse_connect.rb, app/models/user_auth_token.rb and lib/auth/default_current_user_provider.rb. Cover password, links, resets, external bindings, Connect, token issuance and keys. Deploy guards on all nodes before conversion.

## Phase 3 — US1 Retire a shared password (P1, MVP)

**Goal** Preserve the account while replacing shared access with group roles.
**Independent check** Convert a moderator with two sessions, compare FR-003 attributes, change membership as owner, then revert while disabled and recover only with a fresh address.

- [ ] T009 [P] [US1] Cover preview, create and delete contracts for cookies and scoped keys, direct login denial, credential revocation, disabled recovery and role changes in spec/requests/team_accounts_spec.rb.
- [ ] T010 [P] [US1] Exercise stale confirmations, duplicate pairs, last-slot races, lowered limits, address collisions and atomic rollback in spec/services/team_accounts/convert_spec.rb.
- [ ] T011 [P] [US1] Exercise both warnings, preserved profile and history, group staffing and confirmed reversion in spec/system/team_accounts_spec.rb.
- [ ] T012 [US1] Implement admin eligibility, exclusive existing/new group selection, suggested name, category checks and digest over current selection, enrollment, visibility and staff powers in app/services/team_accounts/preview.rb.
- [ ] T013 [US1] Implement Service::Base conversion in app/services/team_accounts/convert.rb with site advisory transaction lock, reload and digest recheck, live limit and pair checks, transactional group creation, interval creation and FR-003 preservation. Clear all credentials, recovery associations, sessions and keys per data-model.md, log via lib/staff_action_logger.rb and disconnect after commit.
- [ ] T014 [US1] Implement atomic primary address replacement and reconciliation on alias changes in app/services/team_accounts/sync_email.rb and app/models/group.rb per research.md. Use first incoming alias or unique example.invalid fallback, abort conflicts and prevent linked group deletion.
- [ ] T015 [US1] Implement confirmed admin reversion under interval lock in app/services/team_accounts/revert.rb with staff logging, immediate loss of delegation, placeholder email and fresh-address-only recovery. Keep disabled reversion available and never restore bindings.
- [ ] T016 [US1] Wire admin preview POST, conversion POST and reversion DELETE in config/routes.rb and app/controllers/admin/team_accounts_controller.rb with strong parameters, CSRF, administrator checks and equivalent scoped access.
- [ ] T017 [US1] Add localized FormKit panel in frontend/discourse/admin/templates/admin-user.gjs and frontend/discourse/admin/components/team-account.gjs with digest confirmation, public disclosure and open staff enrollment warnings, conflict refresh and reversion. Add copy in config/locales/client.en.yml.

## Phase 4 — US2 Answer and maintain official posts (P1)

**Goal** Delegate creation and maintenance while protecting individual credit.
**Independent check** Have one writer reply in a closed topic and another edit a moved legacy answer. Compare personal and team limits, raw access, history and event fields across roster permissions.

- [ ] T018 [P] [US2] Cover discovery, group settings, create, raw GET and edit PUT contracts in spec/requests/team_accounts_spec.rb including scoped clients outside picker categories, closed topics, hidden content, staff writers, slow mode, limits, locks and grace.
- [ ] T019 [P] [US2] Cover guest, restricted, departed and historical attribution on posts, revisions, shared events and retried hooks in spec/services/team_accounts/attribution_spec.rb.
- [ ] T020 [P] [US2] Cover multiple senders, Me defaults, avatars, team-only reply, stale drafts, category changes and legacy editing in frontend/discourse/tests/acceptance/team-accounts-test.js.
- [ ] T021 [US2] Add indexed credit tables and models in db/migrate/20261223000200_create_team_credits.rb, app/models/team_contribution.rb and app/models/team_revision_actor.rb per data-model.md team_contributions.post_id, team_contributions.team_account_id, team_contributions.writer_id, team_contributions.published_at, team_revision_actors.post_revision_id, team_revision_actors.team_account_id and team_revision_actors.editor_id. Respect deletion and anonymization without copying names.
- [ ] T022 [US2] Add eligible team GET and group GET/PUT in config/routes.rb, app/controllers/team_accounts_controller.rb and app/controllers/groups_controller.rb. Use app/services/team_accounts/configure.rb for category changes by managers or staff. Separate roster data from settings-only access and defer review changes to US3.
- [ ] T023 [US2] Authorize optional interval selectors in app/controllers/posts_controller.rb and lib/guardian/team_account_guardian.rb for creation, current raw and edits. Require live membership, personal forum readability and team rights, matching author for edits, independent of discovery categories or personal posting authority. Exclude PM access and preserve ordinary requests.
- [ ] T024 [US2] Carry actor through lib/new_post_manager.rb and lib/post_creator.rb, enforcing team moderation, sender, totals, rate limits and slow mode. Save original credit transactionally before post events and defer reader delivery until commit.
- [ ] T025 [US2] Apply team windows, locks and grace in lib/post_revisor.rb, recording private editor only for actual revisions and preserving public team identity and original writer.
- [ ] T026 [US2] Batch-load legacy team links, credits and viewer permissions in lib/topic_view.rb and app/services/team_accounts/attribution.rb. Gate writer and editor on personal content and roster access, staff-only after reversion even across reconversion. Omit unknown credit.
- [ ] T027 [US2] Project optional team_writer, team_editor and team edit capability in app/serializers/post_serializer.rb and app/serializers/post_revision_serializer.rb. Keep shared caches and broadcasts free of credit and refetch authorized live updates. Update frontend/discourse/app/models/post.ts Fields and frontend/discourse/type-tests/models/post-test.ts.
- [ ] T028 [US2] Add explicit team_attribution scope and principal binding to app/models/web_hook.rb and its admin configuration in frontend/discourse/admin/templates/admin-web-hooks/edit.gjs. Resolve current access per creation/edit delivery and retry in app/jobs/regular/emit_web_hook_event.rb and app/serializers/web_hook_post_serializer.rb, omitting credit by default.
- [ ] T029 [US2] Add localized group Team tab and category FormKit controls in frontend/discourse/app/templates/group.gjs and frontend/discourse/app/components/group-team.gjs respecting roster and settings visibility. Retain existing membership controls.
- [ ] T030 [US2] Integrate team-only reply and edit actions, current raw loading, matching category picker and avatar in frontend/discourse/app/services/composer.js and frontend/discourse/app/models/composer.ts. Persist per-person topic choice and draft interval, default new topics to Me, reset on eligibility loss and require sender-change confirmation.
- [ ] T031 [US2] Render localized writer avatar and byline and permitted revision editor in frontend/discourse/app/components/post.gjs and frontend/discourse/app/components/modal/history.gjs with strings in config/locales/client.en.yml.

## Phase 5 — US3 Review new contributions (P1)

**Goal** Hold writer creations privately for one decision.
**Independent check** Queue a topic and reply, disable review, race approvals and reject the other. Verify one correctly dated publication, no premature alerts and immediate manager posts and writer edits.

- [ ] T032 [P] [US3] Cover 202, queue visibility, perform contract, staff decisions, owner loss, writer departure, bypass rules and toggles in spec/requests/team_accounts_spec.rb.
- [ ] T033 [P] [US3] Test concurrent approval, rejection, rollback, reversion cancellation and post-commit alerts in spec/services/team_accounts/decide_spec.rb.
- [ ] T034 [US3] Create db/migrate/20261223000300_create_team_submissions.rb and app/models/team_submission.rb per data-model.md team_submissions.reviewable_id, team_submissions.team_account_id, team_submissions.decision_by_id, team_submissions.decided_at and team_submissions.post_id including indexes.
- [ ] T035 [US3] Implement app/models/reviewable_team_post.rb and app/services/team_accounts/submit.rb per data-model.md ReviewableTeamPost.status, ReviewableTeamPost.created_by_id, ReviewableTeamPost.created_at, ReviewableTeamPost.category_id, ReviewableTeamPost.topic_id and ReviewableTeamPost.payload (title, raw, tags, reply destination). Intercept writer creations before exemptions in lib/new_post_manager.rb and return pending without posts or alerts.
- [ ] T036 [US3] Restrict viewable_by, list_for and perform in app/models/reviewable.rb and app/models/reviewable_team_post.rb to current team managers and staff, protecting writer fields in app/serializers/reviewable_team_post_serializer.rb.
- [ ] T037 [US3] Implement approve/reject in app/services/team_accounts/decide.rb and cancellation in app/services/team_accounts/revert.rb. Lock interval then submission, preserve pending through disablement, toggles and departure, revalidate decision rights, destination, team limits and content, retain site moderation without duplicate review. Publish atomically at approval with saved credit, return same post on repeat and conflict on opposing decisions.
- [ ] T038 [US3] Enable review updates and actor/team/time logging in app/services/team_accounts/configure.rb and lib/staff_action_logger.rb. Wire localized toggle, pending feedback and queue actions in frontend/discourse/app/components/group-team.gjs, frontend/discourse/app/controllers/composer.js and frontend/discourse/app/components/reviewable-team-post.gjs.

## Phase 6 — US4 Work the team inbox (P2)

**Goal** Give owners revocable team sessions with reliable return.
**Independent check** On web and paired Hub answer a PM, change avatar and preferences, check session method and push, then return. Demote across devices and verify stale actions fail and writers cannot switch.

- [ ] T039 [P] [US4] Cover switch and return contracts, nesting, credential scopes, selector conflicts, renewal, expiry, logout and demotion in spec/requests/team_accounts_spec.rb.
- [ ] T040 [P] [US4] Cover persistent banner, team powers, PM credit, device list and personal restoration in spec/system/team_accounts_spec.rb.
- [ ] T041 [US4] Add credential-bound storage and partial indexes in db/migrate/20261223000400_create_team_switches.rb and app/models/team_switch.rb per data-model.md team_switches.manager_id, team_switches.team_account_id, team_switches.user_auth_token_id, team_switches.user_api_key_id, team_switches.method, team_switches.created_at and team_switches.ended_at.
- [ ] T042 [US4] Implement manager-only nonnested switch and original-credential return after loss of rights in app/services/team_accounts/switch.rb, app/controllers/session_controller.rb and config/routes.rb for web and Hub POST/DELETE.
- [ ] T043 [US4] Resolve effective team after personal authentication in lib/auth/default_current_user_provider.rb. Apply scoped team staff, PM, profile and preference powers while preserving personal accountability. Derive switched sender in app/controllers/posts_controller.rb and lib/post_creator.rb including PM credit, rejecting mismatches and stale actions without personal replay.
- [ ] T044 [US4] Track renewal and remember-me without extending lifetime in app/models/user_auth_token.rb. End grants permanently across devices on removal, demotion, disablement, reversion, logout, expiry or key revocation in app/services/team_accounts/end_switches.rb wired to app/models/group_user.rb, app/models/user_api_key.rb, config/initializers/team_accounts.rb and app/services/team_accounts/revert.rb.
- [ ] T045 [US4] Integrate Hub connection and session listing with manager and method in app/services/user_api_key/device_auth/authorize.rb and app/serializers/user_auth_token_serializer.rb. Reauthorize subscriptions and push dispatch in config/initializers/004-message_bus.rb and app/services/hub_push_notification_pusher.rb.
- [ ] T046 [US4] Add owned teams to web and Hub menus and localized persistent username banner with return in frontend/discourse/app/templates/application.gjs and frontend/discourse/app/components/team-switch.gjs. Refresh identity, device list, caches and subscriptions on both transitions.

## Phase 7 — US5 Coordinate responses (P2)

**Goal** Share team alert state and recent readable work.
**Independent check** Mention the team, compare two menus and mark read in one. Confirm personal counts stay intact, PM previews grant no thread access and the group page excludes unreadable posts.

- [ ] T047 [P] [US5] Cover paged alert and idempotent read contracts, membership loss, PM boundaries, group pagination and live mail routing in spec/requests/team_accounts_spec.rb.
- [ ] T048 [P] [US5] Cover combined counts, cross-menu refresh, preview navigation and group bylines in frontend/discourse/tests/acceptance/team-accounts-test.js.
- [ ] T049 [US5] Scope shared reads and writes in app/services/team_accounts/notifications.rb per data-model.md Notification.user_id, Notification.id and Notification.read. Implement before/limit GET and read PUT in app/controllers/notifications_controller.rb and config/routes.rb with contract previews, separate totals and post-commit personal invalidations.
- [ ] T050 [US5] Resolve current group address at delivery in app/mailers/user_notifications.rb and lib/email/sender.rb, suppressing team notification mail without an incoming alias.
- [ ] T051 [US5] Integrate localized Team tab in frontend/discourse/app/components/user-menu/team-notifications.gjs and frontend/discourse/app/components/user-menu/menu.gjs with authorized refetch, combined badge, shared reads and switched-manager-only PM navigation.
- [ ] T052 [US5] Complete group response in app/controllers/groups_controller.rb and frontend/discourse/app/components/group-team.gjs with roles, categories, review and recent forum posts filtered for readability before pagination. Reuse batched bylines and preserve settings-only access.

## Phase 8 — Polish and cross-cutting concerns

- [ ] T053 [P] Verify Monday UTC boundaries, reconversions, empty samples and quickstart's 40/60 shares, 50% prevalence and four-minute median in spec/models/report_spec.rb.
- [ ] T054 [P] Compare 1 and 140 members and growing post pages in spec/services/team_accounts/attribution_spec.rb. Check bounded query counts and indexed plans for recent posts and notifications.
- [ ] T055 Implement staff-only reports in app/models/concerns/reports/team_accounts.rb registered in app/models/report.rb with config/locales/server.en.yml labels. Follow data-model.md report definitions for weekly counts and writer buckets including switched forum posts, active review share, aggregate approval median and empty results.
- [ ] T056 Audit affected serializer Fields and matching type tests starting at frontend/discourse/app/models/post.ts and frontend/discourse/type-tests/models/post-test.ts. Verify localized keyboard-accessible controls and error states in frontend/discourse/tests/acceptance/team-accounts-test.js.
- [ ] T057 Run remaining migrations, focused RSpec, QUnit, type checks and paired Hub trials per specs/001-team-accounts/quickstart.md. Exercise disabled rollback with guards retained until all reversions. Run bin/lint --fix on changed implementation files.
- [ ] T058 Record four partner conversion/reply trials and SC-003–005 release evidence in specs/001-team-accounts/quickstart.md for the 2027-02-22 beta. Track native Hub dependencies explicitly.
- [ ] T059 At GA targeted for 2027-04-05 change the default in config/site_settings.yml preserving explicit site overrides. Record SC-001–002 survey and matched January–June ticket comparisons by 2027-07-01 in specs/001-team-accounts/quickstart.md.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US4 → US5 → polish. US3 needs publication and reversion. US4 reuses the actor and publication paths and must respect review. US5 needs roster projections and switched inbox authorization. Reports require publication and decision records. Apply each new migration in development and test before exercising dependent models. Keep conversion gated until T008 and review controls hidden until T037.

## Parallel examples

Run T002 with T003 after T001 and T006 with T007 after T005. Within each story, split independent coverage by file before implementing its behavior.

| Story | Concurrent tasks |
| --- | --- |
| US1 | T009 requests, T010 races and T011 browser flow |
| US2 | T018 requests, T019 privacy and T020 composer |
| US3 | T032 queue access and T033 transaction races |
| US4 | T039 session requests and T040 browser flow |
| US5 | T047 API and mail with T048 menu acceptance |

T053 and T054 can run together. Serialize edits to shared request and acceptance files between phases.

## Implementation strategy

Use US1 as a disposable-site MVP checkpoint for safe conversion and recovery. Complete US2 and US3 for the P1 publishing workflow before partner use. Validate each story independently before adding the next. Treat the dated rollout and measurement tasks as follow-up milestones requiring actual trial data.
