---
description: "Team Accounts implementation checklist"
---

# Tasks: Team Accounts

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [contracts](contracts/http.md) and [quickstart](quickstart.md).

**Format** — Paths start at the repository root. [P] marks work that can overlap within the indicated phase. Story numbers follow spec.md. Use the mandatory acceptance scenarios as independent checks. The specification does not request new automated suites, so use the quickstart procedures and available regression suites for validation.

**Shared rules** — Apply contracts/http.md to every endpoint, including authentication, CSRF, strong parameters, localized errors, status codes and scope checks. With each serializer change update affected frontend Fields and matching type tests in the same change. Use localized sentence case, UI Kit, FormKit and accessible responsive BEM styling throughout.

## Phase 1: Setup

- [ ] T001 [P] Prepare isolated development and test databases, Redis, workers and mail capture following specs/001-team-accounts/quickstart.md and snapshot the moderator fixture before conversion.
- [ ] T002 [P] Register team_accounts_enabled and max_team_accounts with beta defaults off and ten in config/site_settings.yml and descriptions in config/locales/server.en.yml. Expose only client-required settings.

## Phase 2: Foundational prerequisites

Complete before starting any story. Use additive per-site schema, database uniqueness, parent key types and UTC timestamps throughout.

- [ ] T003 [P] Create db/migrate/20261223000100_create_team_accounts.rb with active conversion uniqueness and category pair indexes per data-model.md `TeamAccount.id`, `TeamAccount.user_id`, `TeamAccount.group_id`, `TeamAccount.converted_by_id`, `TeamAccount.created_at`, `TeamAccount.review_required`, `TeamAccount.reverted_at`, `TeamAccount.reverted_by_id`, `TeamAccountCategory.team_account_id`, `TeamAccountCategory.category_id`.
- [ ] T004 [P] Define authenticated actor, effective identity and conversion context in lib/auth/team_account_context.rb and endpoint scopes in app/models/api_key_scope.rb and app/models/user_api_key_scope.rb. Reject caller-supplied actor identities and direct team API usernames.
- [ ] T005 Implement active and historical associations, category validation and deleted-category cleanup in app/models/team_account.rb and app/models/team_account_category.rb following T003.
- [ ] T006 Implement live enabled, writer, manager, staff-reviewer and admin policies in lib/guardian/team_account_guardian.rb and include in lib/guardian.rb using data-model.md `GroupUser.group_id`, `GroupUser.user_id`, `GroupUser.owner`. Batch roster lookup for lists.
- [ ] T007 Implement conversion then membership locking and write-time reauthorization in app/services/team_accounts/authorize.rb. Integrate single and bulk staffing changes in app/models/group_user.rb and app/models/group.rb with after-commit invalidations and existing group history.

**Checkpoint** — Resolve current roles from a seeded conversion without changing personal Guardian permissions.

## Phase 3: User Story 1 — Retire a shared password (P1, MVP)

**Goal** — Convert and recover an existing identity safely while group owners control staffing.

- [ ] T008 [P] [US1] Block independent authentication even while disabled in lib/auth/default_current_user_provider.rb, app/controllers/session_controller.rb, app/controllers/users_controller.rb and app/models/user.rb. Guard password, link, provider linking, DiscourseConnect, recovery, factor and key issuance before side effects.
- [ ] T009 [P] [US1] Add atomic staff history entries for conversion, reversion and review changes in app/models/user_history.rb and lib/staff_action_logger.rb with actor, target, time, conversion, group and changed review values per data-model.md Staff action.
- [ ] T010 [P] [US1] Implement first valid group incoming address selection, conflict fallback and unique non-delivering placeholders in app/services/team_accounts/email_address.rb. Refresh on group address changes in app/models/group.rb.
- [ ] T011 [US1] Implement transactional credential removal in app/services/team_accounts/secure_identity.rb covering passwords, recovery addresses, factors, passkeys, linked providers, reset/login tokens, sessions, subscriptions and keys. Replace primary email via T010 and broadcast logout only after commit.
- [ ] T012 [US1] Implement app/services/team_accounts/convert.rb with site advisory lock then user/group locks, confirmed admin, enabled and capacity checks, research.md eligibility exclusions, exclusive existing or new custom group, category validation, T011 and logging. Preserve FR-003 fields and roll back all conflicts.
- [ ] T013 [US1] Implement confirmed admin reversion by conversion id even while disabled in app/services/team_accounts/revert.rb. Close history, release group, log and require fresh placeholder then verified admin recovery. Guard active deletion and merge in app/models/user.rb, app/models/group.rb and app/services/user_merger.rb.
- [ ] T014 [US1] Wire scoped admin POST and DELETE with 201 conversion data and 204 return in config/routes.rb and app/controllers/admin/team_accounts_controller.rb. Expose active conversion to account administration in app/serializers/admin_detailed_user_serializer.rb.
- [ ] T015 [US1] Add conversion and reversion forms in frontend/discourse/admin/templates/admin-user.gjs and frontend/discourse/admin/components/team-account-form.gjs with username-team suggestion, group/category selectors, confirmation, preserved identity, login consequences, open enrollment, staff, roster and PM warnings and admin reset link.

**Independent test** — Run quickstart steps 1 and 6 with no proposals. Race the final slot and group link, compare all preserved fields and old access, exercise every joining mode and ownership change, lower the limit, disable and recover with a new address.

## Phase 4: User Story 2 — Answer as the team (P1)

**Goal** — Publish and edit team forum content while keeping the personal session.

- [ ] T016 [P] [US2] Add db/migrate/20261223000200_create_team_contributions.rb and app/models/team_contribution.rb with publication uniqueness and reporting indexes per data-model.md `TeamContribution.post_id`, `TeamContribution.team_account_id`, `TeamContribution.writer_id`, `TeamContribution.proposal_id`, `TeamContribution.published_at`, `Post.user_id`. Add the proposal foreign key in T023.
- [ ] T017 [P] [US2] Add indexed edit history in db/migrate/20261223000300_create_team_edits.rb and app/models/team_edit.rb per data-model.md `TeamEdit.post_id`, `TeamEdit.team_account_id`, `TeamEdit.editor_id`, `TeamEdit.version`, `TeamEdit.post_revision_id`, `TeamEdit.created_at`.
- [ ] T018 [P] [US2] Implement personal GET /team-accounts.json discovery with summaries, categories and switch eligibility in config/routes.rb and app/controllers/team_accounts_controller.rb. Return live choices on reload.
- [ ] T019 [US2] Implement forum-only creation and team-owned raw/edit authorization in app/services/team_accounts/post_context.rb. Check actor role and destination scope before team Guardian, retain personal read boundaries and allow direct submissions outside picker categories.
- [ ] T020 [US2] Carry context through lib/new_post_manager.rb, lib/post_creator.rb, lib/post_revisor.rb and app/models/reviewable_queued_post.rb including delayed publication. Apply team authorship, counts, notifications, limits, slow mode, locks, windows and grace. Persist original writer and each editor before events even for merged edits, without backfilling legacy writers.
- [ ] T021 [US2] Extend POST, raw GET and conflict-aware PUT in app/controllers/posts_controller.rb. Validate allowed fields and context before cache lookup, partition by actor and conversion and reject stale delegation without personal retry.
- [ ] T022 [US2] Wire frontend/discourse/app/services/team-accounts.js, frontend/discourse/app/models/composer.ts and frontend/discourse/app/components/team-account-picker.gjs into topic, reply and edit actions in frontend/discourse/app/services/composer.js. Enable team-only posting affordances, category-filter Me/team choices, show avatar, revalidate site/person/topic memory, default new or invalid choices to Me and support moved and legacy edits.

**Independent test** — Follow quickstart step 2 on web and scoped API with review off. Compare Me and two teams, shared slow mode, moved edits, stale membership rejection and personal session continuity.

## Phase 5: User Story 3 — Review proposed publications (P1)

**Goal** — Hold writer creations privately until an authorized decision.

- [ ] T023 [P] [US3] Add queue indexes, contribution linkage and state transitions in db/migrate/20261223000400_create_team_proposals.rb and app/models/team_proposal.rb per data-model.md `TeamProposal.team_account_id`, `TeamProposal.writer_id`, `TeamProposal.payload` (validated creation payload including raw, category or topic and reply target), `TeamProposal.created_at`, `TeamProposal.status`, `TeamProposal.decided_by_id`, `TeamProposal.decided_at`, `TeamProposal.post_id`, `TeamProposal.reviewable_id`.
- [ ] T024 [P] [US3] Implement visible group GET and manager/staff PUT configuration in app/controllers/group_team_controller.rb and app/services/team_accounts/configure.rb with conversion checks, category updates and audited review changes preserving pending work.
- [ ] T025 [US3] Intercept validated writer creations in lib/new_post_manager.rb and app/services/team_accounts/submit.rb before public effects. Return private 202 pending results in app/controllers/posts_controller.rb. Bypass team review for managers and all permitted edits.
- [ ] T026 [US3] Implement app/services/team_accounts/decide.rb with conversion then proposal locks, current manager/staff and destination checks, duplicate conflict, rejection or single approval-time creation preserving even departed writers. Roll back failures, defer effects and retain ordinary moderation linkage in app/models/reviewable_queued_post.rb.
- [ ] T027 [US3] Cancel pending and downstream work atomically in app/services/team_accounts/revert.rb and guard delayed creation against closed or disabled conversions in app/models/reviewable_queued_post.rb.
- [ ] T028 [US3] Register group routes and paginated proposal GET and decision POST in config/routes.rb and app/controllers/team_proposals_controller.rb. Filter writer summaries by roster access and return final or site queue status.
- [ ] T029 [US3] Add group Team navigation, route and localized configuration and decision controls in frontend/discourse/app/templates/group.gjs, frontend/discourse/app/routes/group/team.js and frontend/discourse/app/templates/group/team.gjs. Show pending confirmation without public ids in frontend/discourse/app/services/composer.js.

**Independent test** — Run quickstart step 3, including concurrent decisions, staff rejection, review toggle, manager bypass and grace edits. Repeat with site moderation and revert before delayed publication.

## Phase 6: User Story 4 — Work the shared inbox (P1)

**Goal** — Give current owners reversible full team sessions and revocable alerts.

- [ ] T030 [P] [US4] Add origin checks and active uniqueness in db/migrate/20261223000500_create_team_switches.rb and app/models/team_switch.rb per data-model.md `TeamSwitch.team_account_id`, `TeamSwitch.manager_id`, `TeamSwitch.user_auth_token_id`, `TeamSwitch.user_api_key_id`, `TeamSwitch.created_at`, `TeamSwitch.ended_at`.
- [ ] T031 [P] [US4] Add credential/subscription uniqueness in db/migrate/20261223000600_create_team_devices.rb and app/models/team_device.rb per data-model.md `TeamDevice.team_account_id`, `TeamDevice.manager_id`, `TeamDevice.user_api_key_id`, `TeamDevice.browser subscription id`, `TeamDevice.revoked_at`.
- [ ] T032 [US4] Implement manager-only switch and origin-bound return after demotion in app/services/team_accounts/switch.rb and app/controllers/team_switches_controller.rb. Register POST and DELETE in config/routes.rb.
- [ ] T033 [US4] Resolve web and Hub switches before Guardian in lib/auth/default_current_user_provider.rb and lib/auth/team_account_context.rb. Preserve personal renewal, expiry and remember-me, reject stale writes and conflicting selectors, apply full team PM, staff and preference rights with credential guards and carry manager attribution into T020.
- [ ] T034 [US4] Bind Hub and browser registrations in app/services/user_api_key/device_auth/key_creator.rb and app/controllers/push_notification_controller.rb. Check current ownership independently on use and delivery in lib/auth/default_current_user_provider.rb and app/jobs/regular/deliver_push_notification.rb.
- [ ] T035 [US4] Retire switches on expiry or origin revocation and invalidate switches and devices on ownership loss, bulk changes, disablement and reversion in app/services/team_accounts/revoke.rb, app/models/group_user.rb, config/initializers/team_accounts.rb and app/services/team_accounts/revert.rb. Prevent revival on rejoin while retaining pending work on disablement.
- [ ] T036 [US4] Serialize switch id, username, return action and initiating manager in app/serializers/current_user_serializer.rb and app/serializers/user_auth_token_serializer.rb. Bind writes to displayed context in frontend/discourse/app/lib/ajax.ts.
- [ ] T037 [US4] Integrate manager menu, global active username banner and Switch back in frontend/discourse/app/templates/application.gjs and frontend/discourse/app/services/team-accounts.js. Refresh bootstrap and live subscriptions on changes or denial and display manager in frontend/discourse/app/templates/preferences/security.gjs.
- [ ] T038 [US4] Validate the separately shipped native Hub build against specs/001-team-accounts/contracts/http.md for menu, persistent banner, return, device registration and revocation. Record build and parity gaps in specs/001-team-accounts/quickstart.md.

**Independent test** — Run the switching portion of quickstart step 4 on web and Hub. Check PM reply, avatar, preferences, team staff tools, session renewal, stale tabs, writer denial, return and demotion with push enabled.

## Phase 7: User Story 5 — Coordinate responses and identify contributors (P2)

**Goal** — Share notification state, protect contributor identities and measure team activity.

- [ ] T039 [P] [US5] Implement paginated multi-team previews, source labels, separate counts and idempotent team-bound shared reads in app/services/team_accounts/notifications.rb and app/controllers/team_notifications_controller.rb using data-model.md `Notification.user_id`, `Notification.read`, `Notification.data`, `Notification.notification_type`, `Notification.created_at`. Invalidate all current members after commit.
- [ ] T040 [P] [US5] Resolve current group destination at execution in app/jobs/regular/user_email.rb via T010. Suppress team notification mail without a valid address.
- [ ] T041 [P] [US5] Centralize content plus historical roster visibility and integration attribution scope in lib/guardian/team_account_guardian.rb. Batch preload actual writers and revision editors in app/serializers/post_serializer.rb and app/serializers/post_revision_serializer.rb. Keep ordinary authors team-based and omit unknown or concealed identities including nested, cached and excerpt output.
- [ ] T042 [P] [US5] Implement admin reports in app/models/concerns/reports/team_accounts.rb and register in app/models/report.rb with localized labels in config/locales/server.en.yml. Follow plan.md Monday UTC volume, distinct original writer bucket shares, denominator and empty state, active review percentage and approval-range median excluding rejected and cancelled submissions.
- [ ] T043 [US5] Register notifications GET and read PUT in config/routes.rb. Add personal Team menu in frontend/discourse/app/components/user-menu/team-notifications.gjs and frontend/discourse/app/services/team-accounts.js with combined badge, shared refresh and standard PM previews. Require independent access or explicit authorized switch to open PMs.
- [ ] T044 [US5] Bind webhook opt-in to a principal in app/models/web_hook.rb. Filter creation and edit events per recipient at dispatch in config/initializers/012-web_hook_events.rb and app/jobs/regular/emit_web_hook_event.rb. Require matching event and attribution scopes and use authorized invalidations with filtered refetch for live updates in lib/post_alerter.rb.
- [ ] T045 [US5] Extend app/controllers/group_team_controller.rb and frontend/discourse/app/templates/group/team.gjs with permitted owners and other writers, settings and recent activity filtered before pagination. Apply T041 to writer summaries.
- [ ] T046 [US5] Render localized written-by username and avatar and revision editor details only when supplied in frontend/discourse/app/components/post.gjs and frontend/discourse/app/components/modal/history.gjs. Refresh on visibility changes.

**Independent test** — Run the notification portion of quickstart step 4 and step 5. Compare two menus, unchanged personal counts, mail rerouting and suppression, private/public rosters, unreadable posts, revisions and scoped events. Verify four posts, 75/25 shares, 50% review and five-minute median.

## Phase 8: Polish and cross-cutting concerns

- [ ] T047 [P] Compare query counts and PostgreSQL EXPLAIN plans at pilot scale per specs/001-team-accounts/quickstart.md. Remove per-row roster, notification and attribution lookups in app/services/team_accounts/notifications.rb and app/serializers/post_serializer.rb.
- [ ] T048 [P] Check keyboard, mobile layout, translated warnings and theme contrast across all entry points. Complete styles in app/assets/stylesheets/common/team-accounts.scss and strings in config/locales/client.en.yml.
- [ ] T049 Run available regressions, type checks, all six scenarios and scoped error cases in specs/001-team-accounts/quickstart.md and specs/001-team-accounts/contracts/http.md. Record unavailable suites and results. Run bin/lint --fix on changed implementation files.
- [ ] T050 Document schema-first deployment, worker drain, safe disablement and recovery in specs/001-team-accounts/quickstart.md. Keep beta off by default for 2027-02-22 and collect SC-003–005 evidence across all four named partners.
- [ ] T051 Gate the 2027-04-05 default-on change in config/site_settings.yml on partner and native parity results, preserving explicit overrides. Track July 1 survey and comparable half-year ticket outcomes against SC-001–002 in specs/001-team-accounts/quickstart.md.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 and US4 → US5 → polish. US3 and US4 can branch from US2 once publication context exists. Serialize their changes to routes and reversion and rerun both checkpoints after merging. US5 relies on the group tab, proposal timestamps, switch flow and publication records. Run each checkpoint with seeded prerequisites. Complete each phase in listed order except independent [P] batches.

## Parallel examples by story

| Story | Concurrent work |
|---|---|
| US1 | T008 authentication, T009 audit and T010 addresses |
| US2 | T016 contributions, T017 edits and T018 discovery |
| US3 | T023 proposal storage and T024 configuration |
| US4 | T030 session storage and T031 device storage |
| US5 | T039 notifications, T040 mail, T041 visibility and T042 reports |

## Implementation strategy

Demonstrate US1 first in isolation with recovery verified. Add US2 for everyday posting, then integrate review and switching before the P2 coordination layer. Keep production rollout gated on the complete feature, including separately delivered native support. Recheck earlier checkpoints after each increment.
