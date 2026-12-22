---
description: "Implementation tasks for Team Accounts"
---

# Tasks for Team Accounts

**Input** — `specs/001-team-accounts/`  
**Prerequisites** — [spec](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md), and [quickstart](quickstart.md).  
**Format** — Each task has a sequential ID and paths. [P] marks work that can run concurrently after its prerequisites. [USn] identifies a spec story. Proposed file paths identify new files where appropriate.  
**Verification** — The plan and quickstart call for targeted automated coverage. Write each story's tests before the corresponding implementation and verify the expected failure. Use the repository skills for each implementation surface. Data model citations qualify fields with the record names from `data-model.md`.

## Phase 1 — Setup

- [ ] T001 Add localized Team Accounts availability and maximum count settings in `config/site_settings.yml` and `config/locales/server.en.yml` with beta availability off, cap 10, and administrator overrides preserved for the GA transition (FR-016).

## Phase 2 — Foundational prerequisites

- [ ] T002 Define tenant-local migrations and models in `db/migrate/20261209060000_create_team_account_conversions.rb`, `app/models/team_account_conversion.rb`, and `app/models/team_posting_category.rb` for durable conversion epochs, active uniqueness, category uniqueness and deletion cleanup, and active group deletion protection. Apply `data-model.md` fields `Team conversion.ID`, `Team conversion.team user ID`, `Team conversion.group ID`, `Team conversion.review required`, `Team conversion.converted timestamp`, `Team conversion.reverted timestamp`, `Team posting category.Conversion ID`, and `Team posting category.category ID`. Keep former-group history available when a link is retired.
- [ ] T003 Implement live role resolution, active and enabled delegation checks, category eligibility, and a shared locking protocol for lifecycle, group-role and delegated mutations in `lib/guardian/team_account_guardian.rb`, `lib/guardian.rb`, `app/models/team_account_conversion.rb`, and `app/models/group_user.rb`. Keep the active-conversion lookup available independently of the setting. Apply `data-model.md` fields `Group roster.Group`, `Group roster.GroupUser`, and `Group roster.owner flag` (FR-005, FR-016).

## Phase 3 — US1 Convert an existing official account (P1)

**Goal** — Retire shared credentials while preserving the account's public identity and history.  
**Independent test** — Convert a moderator with active credentials and existing posts, verify identity and history, retry credentials with availability enabled and disabled, then revert and complete password reset with the replacement address.

- [ ] T004 [P] [US1] Cover conversion POST and reversion DELETE contracts, validation rollback, concurrent duplicates and cap checks, credential revocation, disabled-feature login protection, and reset after reversion in `spec/requests/admin/team_accounts_controller_spec.rb` and `spec/services/team_account/lifecycle_spec.rb`.
- [ ] T005 [P] [US1] Cover the admin user conversion and reversion forms in `spec/system/admin_team_accounts_spec.rb`.
- [ ] T006 [US1] Implement admin conversion and reversion in `app/services/team_account/convert.rb`, `app/services/team_account/revert.rb`, and `app/services/staff_action_logger.rb`. Serialize capacity and lifecycle changes, validate account, group, categories and email before mutation, create the optional group atomically, preserve identity and group settings, revoke existing credentials under the user credential lock, apply the group address or unique placeholder, audit the initiating admin, and expose the locked lifecycle boundary for review closure and grant revocation (FR-001–004, FR-017).
- [ ] T007 [US1] Enforce converted-account sign-in and credential protections through `app/models/user.rb`, `app/controllers/session_controller.rb`, `app/controllers/users_controller.rb`, `lib/auth/default_current_user_provider.rb`, `app/controllers/user_api_keys_controller.rb`, and `lib/auth/authenticator.rb`. Trace all direct password, email-link, social, DiscourseConnect, token, security key, connected-app and API identity paths to shared checks before side effects. Prevent site-admin elevation while converted.
- [ ] T008 [US1] Wire admin lifecycle routes and responses in `config/routes.rb` and `app/controllers/admin/team_accounts_controller.rb`, including strong params, confirmation inputs, standard errors, 201 conversion and 204 reversion.
- [ ] T009 [US1] Add localized FormKit conversion and reversion controls on the admin user page through `frontend/discourse/admin/components/admin-user-team-account.gjs` and `config/locales/client.en.yml`, with group selection or suggested new group name, scoped categories, and affected credential confirmation.

## Phase 4 — US2 Publish and maintain team posts (P1)

**Goal** — Publish and edit as the team with server-enforced delegation and private individual attribution.  
**Independent test** — Create a topic and reply as a writer, edit a post after recategorization, and submit a stale draft after membership loss. Verify team credit and compare manager, writer and visitor attribution.

- [ ] T010 [P] [US2] Cover delegated create, edit retrieval and update contracts, both identities' permissions, limits, stale membership, alternate channels and attribution redaction in `spec/requests/team_account_posts_spec.rb`.
- [ ] T011 [P] [US2] Cover personal defaults, topic-specific identity persistence, fallback and permitted edits after recategorization in `frontend/discourse/tests/acceptance/team-account-composer-test.js`.
- [ ] T012 [US2] Add transactional attribution storage and associations in `db/migrate/20261209061000_create_team_post_attributions.rb`, `app/models/team_post_attribution.rb`, and `app/models/team_revision_attribution.rb`. Apply `data-model.md` fields `Post attribution.Post ID`, `Post attribution.conversion ID`, `Post attribution.individual author ID`, `Revision attribution.Revision ID`, `Revision attribution.conversion ID`, and `Revision attribution.individual editor ID`. Preserve existing deletion behavior and support legacy posts and grace-period edits.
- [ ] T013 [US2] Authorize delegated creation at shared write boundaries in `lib/new_post_manager.rb`, `lib/post_creator.rb`, `lib/topic_creator.rb`, and `app/controllers/posts_controller.rb`. Require trusted actor/team context across submission channels, validate both identities and category scope before idempotency lookups, distinguish actor and team in submission signatures, and record attribution with team-authored publication before post-commit delivery. Apply team staff presentation, counters, rate limits and slow mode (FR-006–007).
- [ ] T014 [US2] Implement edit retrieval and updates in `app/controllers/posts_controller.rb` and `lib/post_revisor.rb`. Derive identity from the existing post, enforce actor visibility and team author editability including locks and time limits, and attach the actual editor to persisted revisions (FR-008).
- [ ] T015 [US2] Centralize manager, staff, roster and post visibility checks in `lib/guardian/team_account_guardian.rb` and use them in `app/serializers/post_serializer.rb` and `app/serializers/post_revision_serializer.rb` for bylines, revisions, diffs and history. Apply the former-group policy after reversion and omit unavailable identities (FR-014).
- [ ] T016 [US2] Expose eligible roles and team identities through `app/serializers/current_user_serializer.rb`. Add actor-owned draft handling, the avatar identity selector and edit context in `frontend/discourse/app/services/composer.js`, `frontend/discourse/app/components/team-author-selector.gjs`, and `frontend/discourse/app/components/team-post-attribution.gjs`; wire composer and post/revision UI entry points and update affected model Fields interfaces and type tests (FR-005–008, FR-014).

## Phase 5 — US3 Review team submissions (P1)

**Goal** — Hold new writer submissions and publish only after authorized review.  
**Independent test** — Queue a writer topic and reply, submit a manager reply and published-post edit, race approvals, reject an item, and check visibility and eligibility before and after resolution.

- [ ] T017 [P] [US3] Cover review list, count and action boundaries, reviewer scope, ordinary moderation, repeated approval, eligibility failure and lifecycle closure in `spec/requests/team_account_review_spec.rb` and `spec/services/team_account/resolve_submission_spec.rb`.
- [ ] T018 [P] [US3] Cover queue, review actions and visible publication in `spec/system/team_account_review_spec.rb`.
- [ ] T019 [US3] Add the team reviewable and submission metadata in `db/migrate/20261209062000_create_team_review_submissions.rb`, `app/models/team_review_submission.rb`, and `app/models/reviewable_team_submission.rb`. Apply `data-model.md` fields `Review submission.Reviewable ID`, `Review submission.conversion ID`, `Review submission.original writer`, `Review submission.queued payload/destination`, `Review submission.submitted timestamp`, `Review submission.resolved timestamp`, `Review submission.outcome`, and `Review submission.published post ID`.
- [ ] T020 [US3] Route new writer topics and replies into one team-aware decision flow in `lib/new_post_manager.rb` and `app/models/reviewable_queued_post.rb`. Preserve ordinary site moderation, keep pending content private, return the native queued response, and apply normal site rules to manager submissions and edits (FR-010).
- [ ] T021 [US3] Scope manager/staff review UI, counts and actions in `app/controllers/reviewables_controller.rb`, `app/models/reviewable_team_submission.rb`, and `app/services/team_account/resolve_submission.rb`. Under lock recheck destination, team and publication eligibility, retain the original writer even after departure, and commit one approval-time post with attribution and deferred effects. Close pending items in `app/services/team_account/revert.rb`, suspend during feature disable, and retain pending review after setting changes.
- [ ] T022 [US3] Enable the settings PUT contract in `app/controllers/team_accounts_controller.rb`, `app/services/team_account/update_settings.rb`, `config/routes.rb`, and `app/services/staff_action_logger.rb`. Require current manager or authorized staff, validate the category scope and audit review changes. Make review configurable from the Team tab shell in `frontend/discourse/app/templates/group/team.gjs` and `frontend/discourse/app/routes/group/team.js`; finish roster and activity in US5 (FR-009–010, FR-017).

## Phase 6 — US4 Manage the team's inbox and preferences (P2)

**Goal** — Give current managers scoped team access on web and DiscourseHub.  
**Independent test** — Switch on web and Hub, answer a team PM, update preferences, check team push, switch back, then confirm that ownership loss invalidates old grants even after ownership returns.

- [ ] T023 [P] [US4] Cover switch POST/DELETE, switched capability boundaries, session lifetime, downgrade, revocation and Hub device scope in `spec/requests/team_switch_spec.rb` and `spec/requests/team_account_devices_spec.rb`.
- [ ] T024 [P] [US4] Cover menu switching, persistent identity and switch-back, and team inbox and preferences in `frontend/discourse/tests/acceptance/team-account-switch-test.js`.
- [ ] T025 [US4] Implement grant storage, issuance and revocation in `db/migrate/20261209063000_create_team_switched_grants.rb`, `app/models/team_switched_grant.rb`, and `app/services/team_account/switch.rb`. Apply `data-model.md` fields `Switched grant.Manager ID`, `Switched grant.conversion ID`, `Switched grant.backing personal session or scoped device credential`, `Switched grant.lifetime`, and `Switched grant.revocation state`. Invalidate old grants on downgrade, membership removal, disable or reversion and preserve the initiating manager in team session history.
- [ ] T026 [US4] Bind switched context to the personal credential in `lib/auth/default_current_user_provider.rb`, `app/controllers/session_controller.rb`, `config/routes.rb`, and `lib/guardian/team_account_guardian.rb`. Enforce the allowlist across routes, including inbox replies, avatar, notification preferences, logout and switch-back. Preserve normal lifetime and remember-me, restore valid personal context on exit or revocation, enforce category scope for new public sends and record acting-manager attribution through the shared publishing path (FR-011–012, FR-014).
- [ ] T027 [US4] Bind Hub team authorization and push to current grants through `app/services/user_api_key/device_auth`, `app/controllers/user_api_keys_controller.rb`, and `app/services/team_account/device_delivery.rb`. Check manager, scope and destination at access and delivery, and cover retry and revocation semantics. Document the Hub handoff in `specs/001-team-accounts/quickstart.md`.
- [ ] T028 [US4] Wire switch and return controls to the user menu, persistent header and bootstrap in `frontend/discourse/app/components/team-account-switch.gjs`, `frontend/discourse/app/components/team-account-banner.gjs`, `app/serializers/current_user_serializer.rb`, and `config/locales/client.en.yml`. Update affected model Fields interfaces and type tests.

## Phase 7 — US5 Staff the team and follow its activity (P2)

**Goal** — Reuse the group roster and share activity and eligible notifications across teammates.  
**Independent test** — Enroll through existing group flows with a 140-member roster, compare Team tab views, and verify shared read state, personal isolation and manager-only private items.

- [ ] T029 [P] [US5] Cover Team GET and settings PUT contracts, enrollment and historical privacy in `spec/requests/group_team_accounts_spec.rb`.
- [ ] T030 [P] [US5] Cover notification list/count/read contracts, email routing and private visibility in `spec/requests/team_notifications_spec.rb` and `spec/services/team_account/notification_recipient_spec.rb`.
- [ ] T031 [P] [US5] Cover roster, settings, activity and shared notifications in `frontend/discourse/tests/acceptance/group-team-account-test.js`.
- [ ] T032 [US5] Complete Team GET in `app/controllers/team_accounts_controller.rb`, its route in `config/routes.rb`, and the UI in `frontend/discourse/app/templates/group/team.gjs`. Reuse group enrollment and history, independently check roster and per-post visibility, paginate recent activity and roster, and reuse canonical attribution permissions (FR-005, FR-009, FR-014).
- [ ] T033 [US5] Add shared notifications in `app/controllers/notifications_controller.rb`, `app/services/team_account/notifications.rb`, `app/services/team_account/notification_recipient.rb`, and `config/routes.rb`. Use one access predicate for list, counts and read writes, preserve private inbox restrictions, and route team mail using the current incoming address or suppress it. Apply `data-model.md` fields `Notification.team-owned notification`, `Notification.source object`, `Notification.read state`, and `Notification.current incoming address` (FR-013).
- [ ] T034 [US5] Integrate the Team notification tab, eligible unread counts, normal titles and excerpts, and shared refresh in `frontend/discourse/app/components/team-notifications.gjs` and `app/serializers/current_user_serializer.rb`. Preserve personal state and update affected model Fields interfaces and type tests.

## Phase 8 — Polish and cross-cutting concerns

- [ ] T035 [P] Cover scoped administration, settings, create/edit retrieval/update and post-event delivery contracts with unauthorized principals and retries in `spec/requests/team_account_integrations_spec.rb` and `spec/jobs/team_account_webhook_spec.rb`.
- [ ] T036 Implement actor-bound scope checks at the existing team admin, settings and post endpoints in `app/controllers/admin/team_accounts_controller.rb`, `app/controllers/team_accounts_controller.rb`, `app/controllers/posts_controller.rb`, and `app/models/api_key_scope.rb`. Apply per-subscriber entitlement and content/roster checks at dispatch and retry in `app/jobs/regular/emit_web_hook_event.rb` and `config/initializers/012-web_hook_events.rb`. Keep restricted actor data out of generic event arguments, ordinary schemas and caches (FR-015).
- [ ] T037 [P] Implement authorized aggregate reports in `app/models/concerns/reports/team_account_activity.rb` and `app/models/report.rb`, covering weekly posts, distinct-writer distribution, active review share and median approval time. Apply `data-model.md` fields `Audit and report.staff/group history`, `Audit and report.post attribution`, and `Audit and report.review timestamps`. Verify accuracy and existing report permissions in `spec/models/team_account_report_spec.rb` (FR-017).
- [ ] T038 Run the targeted RSpec and QUnit suites and the `specs/001-team-accounts/quickstart.md` scenarios, including query behavior at 140 members, cap 10, repeat approval, credential revocation, raw response redaction and Hub push on the partner build. Record Hub evidence separately in `specs/001-team-accounts/quickstart.md` and run `bin/lint --fix` on changed implementation files.
- [ ] T039 Record launch usability, beta survey and support-ticket measurement steps for SC-001–003 in `specs/001-team-accounts/quickstart.md`. Keep the beta default in `config/site_settings.yml` until the planned GA release and Hub validation, then change the default while preserving site overrides (FR-016).

## Dependencies and execution order

- Setup → Foundation → US1 → US2 → US3 establishes the lifecycle, trusted publishing and review pipeline. US3 exercises its own submissions with seeded team data and does not require switching or notifications.
- US4 follows US2 to reuse attribution and can proceed alongside US3 once shared route and lifecycle edits are coordinated. US5 follows US2 for attribution and US3 for the Team tab settings shell. Its inbox visibility can be tested using manager fixtures before Hub validation.
- Finish the integration and reporting tasks after their respective endpoint and data dependencies. Final quickstart validation follows all implemented stories. The release default follows the GA schedule and partner validation.
- Within each story, write the checks first, then implement storage and policies before wiring server endpoints and UI entry points.

## Parallel execution examples

| Story | Parallel work |
|---|---|
| US1 | T004 lifecycle contracts and T005 admin browser coverage. |
| US2 | T010 delegated post contracts and T011 composer coverage. |
| US3 | T017 queue contracts and T018 review browser coverage. |
| US4 | T023 grant and device contracts and T024 switch acceptance coverage. |
| US5 | T029 Team tab contracts, T030 notification contracts and T031 browser coverage. |

## Implementation strategy

1. Complete setup and foundation, then demo and validate US1 as the conversion MVP on a disposable site.
2. Add US2 and US3 to complete the P1 publishing and review workflows. Validate each with its independent scenario.
3. Add switched access and group operations, coordinating shared lifecycle, bootstrap and routing edits. Complete scoped integration, reporting and release verification before rollout.
