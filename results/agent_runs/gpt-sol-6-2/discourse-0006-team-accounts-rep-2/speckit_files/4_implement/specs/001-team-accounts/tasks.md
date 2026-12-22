---
description: "Implementation tasks for Team Accounts"
---

# Tasks — Team Accounts

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

**Format** — `[ID] [P?] [Story]` followed by an action and repository-relative paths. [P] indicates work that can proceed alongside the named parallel tasks once their prerequisites are met. New file paths are proposed implementation locations. Use repository migration tooling to assign timestamps to the named migrations.

**Verification** — The specification calls for independent story tests and release acceptance. Automate the contract and acceptance cases in the planned Rails and Ember suites. Write story tests before its implementation and confirm that they fail for the expected reason. Follow the applicable Discourse skills and AGENTS.md during implementation.

## Phase 1 — Setup

- [X] T001 Prepare the disposable site and role, content, mail and device fixtures described in `specs/001-team-accounts/quickstart.md` using the versions in `Gemfile` and `package.json`. Use the project's existing test harnesses.

## Phase 2 — Foundational work

- [X] T002 [P] Add the beta-default-off enable setting and configurable default cap of 10 in `config/site_settings.yml`, with descriptions in `config/locales/server.en.yml`.
- [X] T003 [P] Create lifecycle and category tables in `db/migrate/*_create_team_accounts.rb` with foreign keys, active partial unique indexes and category cleanup. Implement the schema constraints for `Team account.User ID`, `Team account.Group ID`, `Team account.review enabled`, `Team account.converter ID`, `Team account.conversion time`, `Team account.reversion time`, `Team category.Team lifecycle ID` and `Team category.Category ID` from `data-model.md`.
- [X] T004 Add lifecycle and category relations, scope validation and historical lookup in `app/models/team_account.rb` and `app/models/team_account_category.rb`. Back the active link with deletion guards in `app/models/user.rb` and `app/models/group.rb`. Follow existing actor anonymization and deletion policy.
- [X] T005 Resolve live delegation in `lib/guardian/team_account_guardian.rb` and `lib/guardian.rb` using `Roster.Existing GroupUser records with owner status` from `data-model.md`. Expose separate writer, manager and staff decisions, and distinguish suspended delegation from active team account status for authentication.

## Phase 3 — US1 Convert an existing account (P1, MVP)

**Goal** — Preserve an existing account's history and public identity while replacing direct credentials with group delegation and supporting recovery after reversion.

**Independent test** — Convert a non-admin moderator, compare profile, history and presentation, check that prior credentials and sessions fail, then revert and recover via reset at the new email.

- [ ] T006 [P] [US1] Add lifecycle contract cases in `spec/requests/team_accounts_spec.rb` for scoped admin conversion and reversion, ineligible targets, duplicate groups, cap contention, email conflicts and rollback. Cover prior credentials, session and challenge invalidation, disabled-feature direct login denial and reset recovery.
- [X] T007 [P] [US1] Add the admin conversion and reversion flow in `spec/system/team_accounts_spec.rb`, including prefilled group creation, preserved presentation and clear errors.
- [X] T008 [US1] Guard password, email link, social and DiscourseConnect sign-in and credential issuance or use for active team users, including while the feature is disabled. Trace browser, API and device paths through `app/services/user_authenticator.rb`, `app/controllers/session_controller.rb`, `lib/auth/default_current_user_provider.rb` and `app/controllers/user_api_keys_controller.rb`. Coordinate issuance with the credential lock.
- [X] T009 [US1] Implement atomic conversion and reversion in `app/services/team_account/convert.rb` and `app/services/team_account/revert.rb`. Serialize the site cap, lock user credentials, jointly commit new groups and lifecycle changes, preserve the User identity, choose the first normalized incoming alias or unique reserved no-reply address, and preserve group mail routing. Clear password and second factors, revoke sessions and connected apps and invalidate outstanding challenges. Close the lifecycle on reversion and schedule ordinary reset recovery to a verified available email after commit.
- [X] T010 [US1] Add the lifecycle contract routes, shared request authorization and response handling in `config/routes.rb` and `app/controllers/admin/users_controller.rb`. Record conversion and reversion through `app/services/staff_action_logger.rb` with staff-visible translated actions.
- [X] T011 [US1] Build conversion confirmation, group selection or creation, category selection and recovery form using FormKit in `frontend/discourse/admin/templates/admin-user/index.gjs` and `frontend/discourse/admin/components/team-account-form.gjs`, with strings in `config/locales/client.en.yml`. Update corresponding frontend payload types and type tests.

## Phase 4 — US2 Publish and maintain team posts (P1)

**Goal** — Publish and edit through the team's public identity with scoped delegation and restricted actor attribution.

**Independent test** — With two writers, publish a topic and reply as the team and edit each as the other writer, including after a move. Compare public and manager views and retry a stale composer after membership removal.

- [ ] T012 [P] [US2] Add create, edit-text, edit and serialized response contract cases in `spec/requests/team_account_posts_spec.rb` and webhook delivery cases in `spec/services/team_account_web_hook_spec.rb`, covering public and authorized fields, historic posts, restricted content, limits, optimistic conflicts, stale selection, retries and personal posting controls.
- [ ] T013 [P] [US2] Add composer and edit acceptance coverage in `frontend/discourse/tests/acceptance/team-accounts-test.js` for multiple eligible teams, avatar, remembered topic choice, default Me and retained drafts after revocation.
- [X] T014 [US2] Implement `Post attribution.Post ID`, `Post attribution.team lifecycle ID`, `Post attribution.original personal writer ID`, `Revision attribution.PostRevision ID`, `Revision attribution.team lifecycle ID` and `Revision attribution.personal editor ID` from `data-model.md` in `db/migrate/*_create_team_post_attributions.rb`, `app/models/team_post_attribution.rb` and `app/models/team_revision_attribution.rb`, including unique lookups and actor deletion rules.
- [X] T015 [US2] Resolve and enforce personal actor and effective author for create, edit-text and edit in `app/services/team_account/posting_context.rb`, `lib/guardian/post_guardian.rb`, `app/controllers/posts_controller.rb` and `config/routes.rb`. Check explicit selection before caching or idempotency and bind request signatures to effective identity. Require actor and team access, apply scope to new content, support moved posts under normal edit rules, and authorize title, category and staff operations separately.
- [X] T016 [US2] Integrate team creation and editing through `lib/new_post_manager.rb`, `lib/post_creator.rb` and `lib/post_revisor.rb`. Keep counters, rate limits, slow mode, sender and public author under the team, persist original writer atomically at publication and record actual editors only for recorded revisions. Preserve normal grace periods and personal posting.
- [X] T017 [US2] Apply current manager or authorized staff and content visibility checks to actor fields and all revision author slots in `app/serializers/post_serializer.rb` and `app/serializers/post_revision_serializer.rb`. Keep signed post envelopes compatible and decide attribution per verified effective recipient at delivery in `config/initializers/012-web_hook_events.rb`, `app/serializers/web_hook_post_serializer.rb` and `app/jobs/regular/emit_web_hook_event.rb`.
- [X] T018 [US2] Wire eligible author options, avatar, successful per-topic selection and stale selection recovery through `frontend/discourse/app/services/composer.js` and `frontend/discourse/app/components/docked-composer.gjs`. Render authorized attribution via `frontend/discourse/app/components/team-post-attribution.gjs`, with localized strings and payload changes in `frontend/discourse/app/models/post.ts` and `frontend/discourse/type-tests/models/post-test.ts`.

## Phase 5 — US3 Review outgoing team content (P2)

**Goal** — Give managers and authorized staff a scoped queue for unpublished writer submissions.

**Independent test** — Enable review, submit a topic and reply as a writer, approve one concurrently from two sessions and reject the other. Check single publication at approval time, original writer attribution and ordinary manager posting and editing.

- [ ] T019 [P] [US3] Add queue access and decision contract cases in `spec/requests/team_account_review_spec.rb` covering list, count, direct fetch, claims, actions and updates, outsider exclusion, role loss, reversion, feature suspension, review-off behavior and changed destination access.
- [X] T020 [P] [US3] Add acceptance coverage for submitting, reviewing, approving and rejecting in `spec/system/team_account_review_spec.rb`, including visible attribution and unpublished rejection.
- [X] T021 [US3] Implement `Review submission.Reviewable identity`, `Review submission.team lifecycle ID`, `Review submission.submitting writer ID`, `Review submission.validated draft and destination`, `Review submission.submission time`, `Review submission.state`, `Review submission.decision actor and time` and `Review submission.published Post ID` from `data-model.md` in `db/migrate/*_create_team_review_submissions.rb`, `app/models/team_review_submission.rb` and `app/models/reviewable_team_post.rb`.
- [X] T022 [US3] Route new writer submissions through team review in `lib/new_post_manager.rb` and `app/services/team_account/decide_submission.rb`. Keep managers and existing post edits on the ordinary path. Lock decisions, revalidate current team lifecycle and destination, retain departed writers' attribution, publish and attribute once at approval time, and release side effects after commit. Preserve pending submissions when review is turned off.
- [X] T023 [US3] Scope review list, count, item, claims, actions and live invalidation to eligible viewers with destination access in `app/models/reviewable.rb`, `app/controllers/reviewables_controller.rb` and `lib/guardian/reviewable_guardian.rb`. Present team items and actions in the existing review UI via `frontend/discourse/app/components/reviewable-team-post.gjs`. Maintain review payload types and type tests.
- [X] T024 [US3] Implement the manager/staff configuration contract and audit review toggles in `config/routes.rb`, `app/controllers/groups_controller.rb`, `app/services/team_account/configure.rb` and `app/services/staff_action_logger.rb`. Wire categories and review controls into a FormKit Team tab in `frontend/discourse/app/routes/group/team.js`, `frontend/discourse/app/templates/group/team.gjs` and `frontend/discourse/app/mapping-router.js`, and update payload types and translations.

## Phase 6 — US4 Work the team inbox and manage the roster (P2)

**Goal** — Give managers a reversible team context for account operations and preserve existing group roster management.

**Independent test** — Switch on web and with a compatible Hub build, reply to a PM, change a preference, verify session attribution, switch back and manage roster membership. Remove ownership mid-session and verify personal identity returns with writer access.

- [ ] T025 [P] [US4] Add browser and device switch and current-session contract cases in `spec/requests/team_account_sessions_spec.rb` for credential binding, expiry, remember-me, reversion, disable/re-enable, role loss and personal staff authority.
- [ ] T026 [P] [US4] Add switch, PM, preference, return and roster workflow acceptance coverage in `spec/system/team_account_switching_spec.rb`, including automatic membership and a 140-member roster.
- [X] T027 [US4] Implement `Switched session.Opaque server-side context`, `Switched session.team lifecycle ID`, `Switched session.origin user ID and credential reference` and `Switched session.device/session timestamps and expiry` from `data-model.md` in `app/services/team_account/switch_context.rb` and `lib/auth/default_current_user_provider.rb`. Bind to the personal credential, recheck ownership on requests and invalidate on switch back, credential revocation and feature disable. Keep personal authority for staff operations.
- [X] T028 [US4] Add switch and return routes and active-context session details in `config/routes.rb`, `app/controllers/session_controller.rb` and `app/serializers/current_user_serializer.rb`. Extend authorized session listings via `app/controllers/users_controller.rb` to identify the originating manager. Apply effective team identity to supported PM, avatar, preference, notification and posting operations through `app/controllers/topics_controller.rb`, `app/controllers/posts_controller.rb`, `app/controllers/users_controller.rb` and `app/controllers/notifications_controller.rb`, retaining actor attribution.
- [X] T029 [US4] Add web user-menu switching and a persistent active team and Switch back affordance in `frontend/discourse/app/components/team-account-switcher.gjs` and `frontend/discourse/app/components/team-account-banner.gjs`, mounted from the existing user menu and application shell. Use existing device authorization for the native contract, and update the current-user Fields and type tests along with localization.
- [X] T030 [US4] Add roster visibility and links to existing ownership and membership controls in `app/controllers/groups_controller.rb` and `frontend/discourse/app/templates/group/team.gjs`. Preserve existing owner assignment, requests, join/leave, email-domain enrollment and group logs.

## Phase 7 — US5 Follow team activity (P3)

**Goal** — Surface shared activity in personal sessions with viewer-aware notifications, recent posts and restricted attribution.

**Independent test** — Generate a team mention, restricted activity and a team post, compare viewer roles, then mark a team notification read in one member session and verify the other updates while personal counts remain intact.

- [ ] T031 [P] [US5] Add feed, read, group activity and delivery contract cases in `spec/requests/team_account_notifications_spec.rb` and `spec/services/team_account_delivery_spec.rb` for visibility, multi-team totals, personal state isolation, shared read, pending-job role changes, absent incoming address and verified push devices.
- [ ] T032 [P] [US5] Add Team notification tab and recent activity acceptance cases in `frontend/discourse/tests/acceptance/team-account-activity-test.js`, comparing writers, managers, staff and public views.
- [X] T033 [US5] Implement `Team notification.Existing Notification row owned by the team User`, `Team notification.content linkage` and `Team notification.shared read bit` from `data-model.md` through `app/queries/notification/feed.rb`, `app/controllers/notifications_controller.rb` and `config/routes.rb`. Reuse one actor-aware scope for paginated feed, unread counts and idempotent reads. Send viewer-safe refetch invalidations and combine eligible counts with the personal total.
- [X] T034 [US5] Implement delayed group-address email and manager device push in `app/services/notification_emailer.rb` and `app/services/hub_push_notification_pusher.rb`. Revalidate lifecycle, viewer role, content, destination and device settings at delivery. Suppress group email without an incoming address and queue delivery outside posting requests.
- [X] T035 [US5] Add a personal Team notification tab with team selection, usual titles and excerpts, shared read actions and badge refresh in `frontend/discourse/app/components/team-notifications-tab.gjs` and `frontend/discourse/app/services/team-notifications.js`. Wire it into the existing notification menu, localize strings and update affected Fields and type tests.
- [X] T036 [US5] Return the newest 20 accessible published team posts via `app/controllers/groups_controller.rb` and `app/serializers/team_account_serializer.rb` and render them in `frontend/discourse/app/templates/group/team.gjs`. Batch attribution lookup, apply the same per-post policy and omit unknown historic actors.

## Phase 8 — Polish and cross-cutting concerns

- [X] T037 Add staff reporting in `app/models/concerns/reports/team_accounts.rb` and `config/locales/server.en.yml` for site-local weekly attributed posts, active teams bucketed by distinct writers including zero, active review-enabled share and median approved submission latency in the window. Verify against known fixtures per `specs/001-team-accounts/quickstart.md`.
- [ ] T038 Run focused Rails and QUnit suites, auth, group, post, review, notification and webhook regressions, `pnpm lint:types` and `bin/lint --fix` on changed implementation files. Exercise the full role matrix, concurrent decisions and 140-member roster in `specs/001-team-accounts/quickstart.md`.
- [ ] T039 Record device smoke results, app release dependency and rollout checkpoints in `specs/001-team-accounts/quickstart.md`. Verify switch, return, revocation and push with the matching Hub build when available. Track beta enablement and the GA default change in `config/site_settings.yml` for their respective releases, and record partner survey, support ticket comparison and first-attempt completion against SC-001, SC-002 and SC-005 in `specs/001-team-accounts/spec.md` as release validation inputs.

## Dependencies and execution order

- Setup → Foundation → US1 → US2 → US3 → US4 → US5 → Polish is the integration order. Use converted team fixtures for downstream story tests.
- T002 and T003 can start together after setup. T004 needs the schema. T005 needs the model and settings. Complete direct-auth guards before exposing conversion.
- US2 establishes posting and attribution consumed by review and switched posting. US3 supplies Team tab and configuration used by US4 and US5. The switch contract supplies the mobile identity needed for team push. Serialize overlapping changes to routes, controllers and Team tab templates. Within stories, complete persistence and policies before wiring endpoints and UI.
- T037 needs publication, configuration and review data. T038 follows integration. T039 includes a native release dependency and time-bound partner measurements.

## Parallel examples

| Story | Independent work once story prerequisites are ready |
|---|---|
| US1 | T006 request contract and T007 admin system flow |
| US2 | T012 backend cases and T013 Ember composer cases |
| US3 | T019 queue contract and T020 review system flow |
| US4 | T025 browser/device contract and T026 switch and roster system coverage |
| US5 | T031 feed and delivery cases and T032 Ember activity cases |

## Implementation strategy

Validate setup, foundation and US1 first. The conversion and recovery workflow is the first demo milestone. Add US2 for the first increment that supports shared posting. Deliver review, switching and activity in dependency order, running each story's independent test before moving to the next increment. Run the combined quickstart before beta enablement and coordinate the matching DiscourseHub release before general availability.


## Verification still open

- The focused fixtures and browser paths cover the main workflows. Unchecked test tasks retain their remaining contract or acceptance cases, including the full direct-authentication, role, destination, and delivery matrices.
- A compatible DiscourseHub build and a reachable test site are required for native smoke testing. Partner outcomes and the GA setting change are release activities.
