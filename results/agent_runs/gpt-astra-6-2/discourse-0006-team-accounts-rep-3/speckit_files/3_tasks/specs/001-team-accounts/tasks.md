---
description: "Implementation tasks for Team Accounts"
---

# Tasks: Team Accounts

Use [the plan](plan.md) for architecture, [the specification](spec.md) for acceptance scenarios, [research](research.md) for lifecycle decisions and [the interface contracts](contracts/interfaces.md) for authorities, response shapes and errors. Paths below are repository-relative. For each new or changed JSON field, update the corresponding frontend Fields interface and type test in the same task. Translate UI and server strings in the corresponding English locale. Use existing Rails APIs, FormKit and Discourse UI primitives.

## Phase 1 — Setup

- [ ] T001 Register the beta enable switch and site cap from FR-15 in `config/site_settings.yml` and translate their descriptions in `config/locales/server.en.yml`. Expose only settings needed by clients.

## Phase 2 — Foundation

- [ ] T002 Add lifecycle and picker tables in `db/migrate/20261223000001_create_team_accounts.rb`. Implement the keys, history and indexes defined by data-model.md for TeamAccount.id, TeamAccount.user_id, TeamAccount.group_id, TeamAccount.converted_by_id, TeamAccount.converted_at, TeamAccount.reverted_by_id, TeamAccount.reverted_at, TeamAccount.review_required, TeamAccountCategory.team_account_id and TeamAccountCategory.category_id.
- [ ] T003 Map active and historical conversions in `app/models/team_account.rb` and `app/models/team_account_category.rb`. Protect active backing groups against deletion in `app/models/group.rb` while permitting historical visibility to become unavailable.
- [ ] T004 Implement live writer, manager, configuration and historical member-list visibility checks in `lib/guardian/team_account_guardian.rb` and wire into `lib/guardian.rb`. Derive roles from data-model.md fields GroupUser.group_id, GroupUser.user_id and GroupUser.owner. Separate enabled-state checks for delegation from direct-login exclusion and administrative recovery.
- [ ] T005 Resolve scoped integration or session credentials to a human actor in `app/services/team_accounts/resolve_actor.rb`. Require the action scope and current eligibility, keep the actor distinct from the effective user and reject unauthorized or ambiguous selectors before side effects.

## Phase 3 — US1 Retire the shared password (P1, MVP)

**Goal and independent check.** Convert a signed-in moderator with a badge and an old answer. Compare all FR-02 attributes, exercise staffing through the original group and revert with a fresh email. Confirm only the intended personal login works after reset.

- [ ] T006 [P] [US1] Specify admin POST/DELETE authorization, 201/204 responses, conflicts, rollback with intact credentials, cap races and disabled-state recovery in `spec/requests/admin/team_accounts_spec.rb`.
- [ ] T007 [P] [US1] Cover the old browser, password, email links, social linking and DiscourseConnect across conversion, suspension and reset in `spec/system/team_account_lifecycle_spec.rb`. Compare the public profile and old post and exercise admission, removal and owner demotion.
- [ ] T008 [US1] Guard active team users at authentication lookup, linking and issuance in `app/controllers/session_controller.rb`, `app/controllers/users_controller.rb` and `lib/auth/default_current_user_provider.rb`, including external providers, reset links and alternate API credentials. Apply the guard even during suspension.
- [ ] T009 [US1] Implement `app/services/team_accounts/convert.rb` with site-local serialization and user/group locks. Recheck admin, cap, eligibility, group uniqueness and last accessible admin. Create or reuse the group, save categories, replace emails per research.md, retire all credentials, links, grants and sessions atomically and record the staff action on success.
- [ ] T010 [US1] Implement `app/services/team_accounts/revert.rb` to lock and retire the conversion, invalidate delegated access, cancel pending submissions when present, preserve history, install the validated new email and issue a reset after commit. Log the reversion and allow recovery during suspension.
- [ ] T011 [US1] Expose conversion and reversion contracts in `config/routes.rb` and `app/controllers/admin/team_accounts_controller.rb` with scoped integration access, required parameters and documented errors.
- [ ] T012 [US1] Add the Team account action to `frontend/discourse/admin/templates/admin-user/index.gjs` with existing/new group choice, suggested name, categories, explicit confirmation and new-email reversion. Preserve existing group staffing and history controls.

## Phase 4 — US2 Answer and maintain posts as the team (P1)

**Goal and independent check.** Publish as one writer and edit as another after moving the topic. Compare team versus Me permissions, counters, notifications, author, source and revision visibility.

- [ ] T013 [P] [US2] Cover POST, delegated edit-source GET and PUT contracts, personal and scoped integration calls, pre-conversion posts, stale roles, outside-category targets, team limits, locks and version conflicts in `spec/requests/team_posts_spec.rb`.
- [ ] T014 [P] [US2] Cover overlapping eligible teams, Me defaults, remembered topic choice, avatar and eligibility changes in `frontend/discourse/tests/acceptance/team-accounts-composer-test.js`.
- [ ] T015 [US2] Add attribution tables and indexes in `db/migrate/20261223000002_create_team_attributions.rb` and model associations in `app/models/post.rb` and `app/models/post_revision.rb` per data-model.md fields TeamPostAttribution.post_id, TeamPostAttribution.team_account_id, TeamPostAttribution.writer_id, TeamRevisionAttribution.post_revision_id, TeamRevisionAttribution.team_account_id and TeamRevisionAttribution.editor_id.
- [ ] T016 [US2] Resolve delegation before filtering or duplicate checks in `app/controllers/posts_controller.rb`. Pass actor and team through `lib/new_post_manager.rb` and `lib/post_creator.rb`. Apply team content permissions, slow mode, limits, author, counts and notifications. Save attribution with the post per data-model.md Post.user_id and preserve personal behavior.
- [ ] T017 [US2] Implement the narrow edit-source route in `config/routes.rb` and `app/controllers/posts_controller.rb`. Authorize read and update against current membership, team ownership and team edit rules regardless of category. Carry editor into `lib/post_revisor.rb`, preserving conflicts, grace edits and the original writer.
- [ ] T018 [US2] Batch-load and conditionally serialize original writer and revision editor in `app/serializers/post_serializer.rb` and `app/serializers/post_revision_serializer.rb`. Gate revision diffs, embeds and caches by historical group visibility. Render permitted “written by” details on posts and revisions, including omission for unknown contributors.
- [ ] T019 [US2] Expose category/topic-scoped eligible identities and edit capabilities through `app/serializers/current_user_serializer.rb` and the composer bootstrap. Wire picker, avatar, edit affordance, source load and submit into `frontend/discourse/app/components/docked-composer.gjs` and the composer model. Remember choice per person/topic, re-evaluate on changes and fall back to Me.
- [ ] T020 [US2] Capture the mutation actor for created/edited events including grace edits in `app/models/web_hook.rb`. Enrich only at dispatch in `app/jobs/regular/emit_web_hook_event.rb` after checking recipient scope, topic and historical group visibility on every attempt. Use anonymous visibility for unbound recipients.

## Phase 5 — US3 Review the team’s public statements (P1)

**Goal and independent check.** Queue a writer topic and replies, approve and reject as eligible reviewers, then verify publication time, attribution and notifications. Exercise manager direct publication and immediate writer edits.

- [ ] T021 [P] [US3] Cover group configuration PUT, queue visibility/counts, review action PUT, concurrent decisions, revocation and scoped integration errors in `spec/requests/team_reviews_spec.rb`.
- [ ] T022 [P] [US3] Cover pending, approved, rejected and cancelled effects on posts, notifications, editor revisions and writer attribution in `spec/models/reviewable_team_submission_spec.rb`.
- [ ] T023 [US3] Implement `app/models/reviewable_team_submission.rb` with indexed state and decision persistence per data-model.md fields “Team submission.team_account_id”, “Team submission.submitting user”, “Team submission.submitted_at”, “Team submission.proposed params”, “Team submission.topic/category target”, “Team submission.decision reviewer/time” and “Team submission.resulting post reference”. Connect cancellation to `app/services/team_accounts/revert.rb`.
- [ ] T024 [US3] Route review-required writer creations through the standard queued response in `lib/new_post_manager.rb`. Keep manager submissions and published edits on ordinary moderation paths. Scope queue results, counts and actions in `app/models/reviewable_team_submission.rb` to live team managers and content-authorized staff.
- [ ] T025 [US3] Implement decision handling in `app/services/team_accounts/decide_submission.rb`. Lock conversion and submission in consistent order, revalidate live actor, reviewer, target, params and enablement, and publish once at approval time through the team pipeline. Keep rejection unpublished and retain the decision for reporting.
- [ ] T026 [US3] Add group configuration GET/PUT routing and authorization in `config/routes.rb` and `app/controllers/group_team_accounts_controller.rb`. Replace categories atomically and log review changes. Add Team tab settings for managers/staff in `frontend/discourse/app/templates/group/team.gjs`, with the group route/navigation and standard review queue actions.

## Phase 6 — US4 Work an inbox shift (P2)

**Goal and independent check.** Switch a non-staff owner on web and Hub, answer a PM, change avatar, receive push and switch back. Inspect Sessions, expire one credential and remove ownership mid-shift.

- [ ] T027 [P] [US4] Specify session POST/DELETE on personal browser and scoped Hub credentials, effective bootstrap, independent devices, expiry, stale mutation rejection and writer denial in `spec/requests/team_sessions_spec.rb`.
- [ ] T028 [P] [US4] Cover device-specific push, lost ownership, suspended feature and personal delivery after return in `spec/services/hub_push_notification_pusher_spec.rb`.
- [ ] T029 [US4] Add bindings in `db/migrate/20261223000003_add_team_credential_bindings.rb` and associations in `app/models/user_auth_token.rb` and `app/models/user_api_key.rb` per data-model.md fields “Delegated credential.team_account_id” on UserAuthToken.team_account_id and UserApiKey.team_account_id. Preserve individual ownership, rotation, remember-me, expiry and original scopes.
- [ ] T030 [US4] Implement credential-local switch and return routes in `config/routes.rb` and `app/controllers/session_controller.rb`. Recheck personal eligibility, active conversion, setting and live ownership per request in `lib/auth/default_current_user_provider.rb`. Clear invalid bindings, fail stale mutations, and explicitly clear affected bindings on reversion.
- [ ] T031 [US4] Infer bound team for inbox, preferences and content creation, reject conflicting selectors and attribute switched PMs to the manager in `app/controllers/posts_controller.rb`. Apply team notification preferences and revalidate binding at device delivery in `app/services/hub_push_notification_pusher.rb`.
- [ ] T032 [US4] Expose manager and working identity through `app/serializers/current_user_serializer.rb` and `app/serializers/user_auth_token_serializer.rb`. List bound browser and Hub credentials under team Sessions. Add manager switch controls to `frontend/discourse/app/components/user-menu/menu.gjs` and mount an accessible global identity banner with Switch back for every page and Hub web view.

## Phase 7 — US5 Coordinate responses and identify contributors (P2)

**Goal and independent check.** Deliver a mention and a PM, read an item as one writer and compare both writers’ menus. Compare a visitor’s post and group tab with those of an authorized viewer.

- [ ] T033 [P] [US5] Specify notification GET/read PUT and group GET contract shapes, 204 idempotent reads, pagination and visibility before pagination in `spec/requests/team_triage_spec.rb`. Include hidden posts, private member lists, removed members and public rosters.
- [ ] T034 [P] [US5] Exercise shared counts, PM excerpts, inbox restrictions, multiple teams and group Team tab visibility in `frontend/discourse/tests/acceptance/team-accounts-triage-test.js`.
- [ ] T035 [US5] Implement routes in `config/routes.rb` and list/read in `app/controllers/notifications_controller.rb` over data-model.md fields Notification.user_id, “Notification.read flag” and “Notification.usual notification data”. Check live membership, paginate, combine distinct counts and broadcast content-free invalidations after commit.
- [ ] T036 [US5] Add the personal Team tab to `frontend/discourse/app/components/user-menu/menu.gjs`, fetch standard titles/excerpts and combined counts, mark shared rows read and refresh on invalidation without granting access to linked PMs.
- [ ] T037 [US5] Resolve the current incoming mailbox at delivery in `app/mailers/user_notifications.rb` and the team email job path. Suppress delivery without a usable address or during suspension. Cover mailbox changes and absence in `spec/mailers/user_notifications_spec.rb`.
- [ ] T038 [US5] Complete `app/controllers/group_team_accounts_controller.rb` and `frontend/discourse/app/templates/group/team.gjs` with visible roster/roles, categories, review status and paginated recent attributed posts. Scope posts before pagination, preload identities and filter both route and navigation using group/member-list visibility. Keep settings mutation authorization separate.

## Phase 8 — Polish and cross-cutting validation

- [ ] T039 Implement four report concerns under `app/models/concerns/reports/` and register them in `app/models/report.rb` per data-model.md reporting definitions. Verify publication-week totals, distinct-writer buckets with numerator/denominator, review adoption, median approval latency and empty samples in `spec/models/report_spec.rb`.
- [ ] T040 Exercise the 140-person roster and bounded query counts for picker, post/revision loads, menu counts and group pagination in `spec/requests/team_account_scale_spec.rb`. Verify staffing history for joins, requests, domain enrollment, manual changes and ownership changes.
- [ ] T041 Verify per-recipient payloads on retry, hidden and historical groups, grace edits and missing identities in `spec/jobs/emit_web_hook_event_spec.rb`. Run the focused Rails, QUnit and lint commands in `specs/001-team-accounts/quickstart.md`, including all new specs and confirmation that the frontend filter finds the cases.
- [ ] T042 Execute and record paired-device and partner acceptance against `specs/001-team-accounts/quickstart.md`, including suspension, reversion and zero-admin journeys. Stage the April 5 GA default change in `config/site_settings.yml` separately from beta, preserving explicit choices. Track July survey and ticket outcomes against SC-01/02 on their measurement dates.

## Dependencies and parallel execution

Setup → foundation → US1 lifecycle MVP → US2 team posting. US3 review and US4 shifts both consume US2’s actor-aware posting pipeline and can proceed independently after US2. US5 completes the group tab introduced in US3 and shares menu integration with US4. Land those shared surfaces before integrating US5. Complete all stories before final acceptance. The writer notification check in the full shift journey becomes available with US5.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T006 request contracts and T007 browser lifecycle scenarios |
| US2 | T013 Rails contracts and T014 composer acceptance |
| US3 | T021 configuration/decision contracts and T022 publication effects |
| US4 | T027 session contracts and T028 delivery coverage |
| US5 | T033 triage contracts and T034 menu/group acceptance |

## Implementation strategy

Write the listed story checks first and confirm they expose missing behavior. Deliver phases 1–3 as the lifecycle MVP and validate conversion, live staffing eligibility and recovery before enabling delegation. Add US2 for the first end-to-end writer journey, then review and manager shifts, then shared triage. Validate each increment against its independent check and run the complete quickstart before partner rollout.
