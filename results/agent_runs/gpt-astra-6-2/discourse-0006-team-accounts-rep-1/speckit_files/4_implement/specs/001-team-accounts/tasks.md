---
description: "Implementation tasks for Team Accounts"
---

# Tasks: Team Accounts

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP and UI contracts](contracts/team-accounts.md) and [validation guide](quickstart.md).

Paths start at the repository root. Each story begins with regression coverage for its specified acceptance scenarios. Establish the failing behavior before implementing the story. For every changed serializer, update the corresponding frontend Fields and type test in the same change. Translate new strings in the appropriate client or server locale. A [P] marker identifies work that can overlap as described under execution order.

## Phase 1 — Setup

- [X] T001 Prepare the development and test databases and locked Ruby/pnpm environments using the commands in specs/001-team-accounts/quickstart.md. Establish separate admin, team, owner, two writer and outsider identities with the specified historical posts, categories and permissions.

## Phase 2 — Foundation

- [X] T002 [P] Add beta availability and conversion capacity settings in config/site_settings.yml and descriptions in config/locales/server.en.yml per data-model.md (`Audit and settings.availability`, `Audit and settings.maximum active conversions`). Expose availability for UI discovery.
- [X] T003 [P] Add additive pairing/category schema in db/migrate/20261223000001_create_team_account_generations.rb and associations in app/models/team_account_generation.rb and app/models/team_category.rb. Implement data-model.md fields `Team account generation.primary key`, `Team account generation.user_id`, `Team account generation.group_id`, `Team account generation.converted_by_id`, `Team account generation.review_required`, `Team account generation.created_at`, `Team account generation.reverted_at`, `Team category.generation` and `Team category.category`, including active-only uniqueness and category deletion behavior.
- [X] T004 Build shared live role, effective author and historical roster-disclosure checks in lib/guardian.rb and app/services/team_account/resolve_actor.rb. Implement data-model.md `GroupUser.membership` and `GroupUser.owner` using the authenticated individual, credential scope, feature state and current generation. Reject forged writer IDs and unsupported selectors. Preserve personal action semantics.

## Phase 3 — US1 · Convert and recover an established account (P1, MVP)

**Independent check** — Convert a signed-in moderator, follow saved profile/post URLs, try every direct sign-in path, then revert and redeem the reset at the new address.

- [X] T005 [P] [US1] Cover convert/revert request shapes, roles, status codes, preservation, email conflict, duplicate pairing and concurrent final-slot attempts in spec/requests/admin/team_accounts_controller_spec.rb. Assert rejected attempts leave credentials and sessions intact.
- [X] T006 [P] [US1] Cover old sessions, concurrent credential issuance, direct sign-in methods, suspension and post-reversion recovery in spec/requests/team_account_authentication_spec.rb.
- [X] T007 [US1] Implement conversion in app/services/team_account/convert.rb with the site lock, eligibility checks, optional group creation, address selection, complete credential retirement and after-commit invalidation from data-model.md transition 1. Log the converting admin and pairing via lib/staff_action_logger.rb.
- [X] T008 [US1] Implement reversion in app/services/team_account/revert.rb per transition 2, including admin recovery during suspension, retained generation, audit and after-commit reset to the validated new address. Guard linked user/group deletion in app/models/user.rb and app/models/group.rb.
- [X] T009 [US1] Gate password, recovery, passkey, email link/code, social and DiscourseConnect entry points before linking or credential issuance in app/controllers/session_controller.rb and the corresponding login callbacks. Serialize issuance with conversion. Reject direct team credentials in lib/auth/default_current_user_provider.rb and unidentified inbound writes in lib/email/receiver.rb even when delegation is suspended.
- [X] T010 [US1] Wire admin POST/DELETE operations in config/routes.rb and app/controllers/admin/team_accounts_controller.rb to the services. Implement the contract's 201 payload, 204 recovery response, conflict/validation responses and scoped integration access.
- [X] T011 [US1] Add the admin Team account flow to frontend/discourse/admin/templates/admin-user/index.gjs with FormKit group selection/creation, suggested name, categories, enrollment and credential consequences, confirmation and new-address recovery. Verify preserved staff styling and profile history via the normal UI.

## Phase 4 — US2 · Publish and edit as the team (P1)

**Independent check** — Writer A creates a topic and replies where only the team can reply. Writer B loads and edits a historical FAQ outside the picker categories. Check personal posting, limits, locks and folded edits.

- [X] T012 [P] [US2] Cover POST and edit-data GET/PUT contracts, stale membership, shared throttling, PM denial, edit conflicts, original writer and grace-period behavior in spec/requests/posts_controller_spec.rb.
- [X] T013 [P] [US2] Exercise composer availability, team avatar, Me, remembered per-operator/topic choice and stale selection in frontend/discourse/tests/acceptance/team-account-composer-test.js.
- [X] T014 [US2] Add provenance and revision references in db/migrate/20261223000002_add_team_post_provenance.rb and app/models/team_post_provenance.rb per data-model.md `Team post provenance.post_id`, `Team post provenance.generation_id`, `Team post provenance.writer_id`, `PostRevision.individual team editor reference` and `PostRevision.generation reference`. Leave historical posts without provenance.
- [X] T015 [US2] Resolve team_account_id before filtering params or checking permissions in app/controllers/posts_controller.rb. Authorize create with team topic/category permissions independently of picker categories. Authorize raw for editing and PUT only on editable team-owned posts, leaving other raw routes scoped normally. Preserve existing response shapes, including enqueue.
- [X] T016 [US2] Carry the verified actor through lib/new_post_manager.rb and lib/post_creator.rb. Apply team limits and slow mode across operators, preserve ordinary moderation, atomically record original writer, and attribute byline, counters and notifications to the team. Support verified switched actors through the same path.
- [X] T017 [US2] Carry the team and individual editor through lib/post_revisor.rb. Apply ordinary ownership, time, lock and grace decisions as the team, recording editor/generation only when a revision is created.
- [X] T018 [US2] Expose eligible teams and delegated compose/edit capabilities through app/serializers/current_user_serializer.rb and relevant topic/post serializers. Integrate author selection and avatar into frontend/discourse/app/components/docked-composer.gjs and frontend/discourse/app/services/composer.js. Support team-only compose permissions and edits outside discovery categories. Default new topics to Me and submit the chosen team explicitly.

## Phase 5 — US3 · Review outgoing topics and replies (P1)

**Independent check** — Queue a writer topic and reply, reject one and approve the other twice concurrently. Verify invisibility before approval, original writer and approval timestamp after publication, direct manager posting and immediate edits.

- [X] T019 [P] [US3] Cover settings GET/PUT and review list/detail/actions in spec/requests/reviewables_controller_spec.rb and spec/requests/group_team_controller_spec.rb, including foreign managers, gated writer identity, restricted actions and conflicting terminal decisions.
- [X] T020 [P] [US3] Cover shared limits, rollback, concurrent approval, writer departure, reversion, ordinary moderation and absence of pre-approval counters/notifications in spec/services/team_account/review_submission_spec.rb.
- [X] T021 [US3] Add submission persistence in db/migrate/20261223000003_create_team_submissions.rb and app/models/team_submission.rb per data-model.md `Team submission.reviewable_id`, `Team submission.generation_id`, `Team submission.writer_id`, `Team submission.submitted_at`, `Team submission.decided_at`, `Team submission.reviewer_id`, `Team submission.outcome` and `Team submission.published_post_id`. Keep ordinary post options in the reviewable payload and index the queue for decision queries.
- [X] T022 [US3] Implement group Team GET/PUT settings and capabilities in config/routes.rb and app/controllers/group_team_controller.rb. Enforce group visibility and live manager/staff update permissions, validate categories, and audit review changes with actor/account/group. Add the group route/tab and FormKit controls in frontend/discourse/app/templates/group.gjs and frontend/discourse/app/templates/group/team.gjs.
- [X] T023 [US3] Intercept writer topics and replies before publication in lib/new_post_manager.rb, including staff-team submissions. Charge limits once, enqueue atomically, and preserve ordinary moderation separately. Exempt permitted edits and direct manager posts from team review.
- [X] T024 [US3] Scope discovery/detail and permitted actions in app/controllers/reviewables_controller.rb and app/models/reviewable_queued_post.rb. Expose submission time and authorized writer. Implement transactional approve/reject per data-model.md transition 3, live writer eligibility, decision times, existing-result replay and 409 on conflicting action. Cancel pending items in app/services/team_account/revert.rb. Verify both editorial actions through the review UI.

## Phase 6 — US4 · Work a manager inbox shift (P1)

**Independent check** — A non-staff owner switches on web and Hub, answers a team PM, changes avatar, registers push and switches back. Demote during another shift and verify both next request and push delivery. Deny the same switch to a writer.

- [X] T025 [P] [US4] Exercise cookie and scoped Hub switch contracts, parent renewal/expiry, remember-me, demotion/re-promotion races, disablement, reversion and per-device isolation in spec/requests/session_controller_spec.rb.
- [X] T026 [P] [US4] Cover menu switching, persistent banner including admin, Sessions attribution and return to the personal identity in spec/system/team_account_switch_spec.rb.
- [X] T027 [US4] Introduce device bindings in db/migrate/20261223000004_create_team_switch_bindings.rb and app/models/team_switch_binding.rb per data-model.md `Switch binding.Generation`, `Switch binding.manager_id`, `Switch binding.parent UserAuthToken`, `Switch binding.parent UserApiKey` and `Switch binding.team push registration`. Enforce the parent exclusivity and uniqueness across concurrent switches.
- [X] T028 [US4] Implement POST/DELETE switch in app/controllers/session_controller.rb and config/routes.rb and scoped mobile resolution in lib/auth/default_current_user_provider.rb. Return effective and originating identities. Revalidate parent, scope and manager role per request, retain ordinary lifetime and support return during invalidation. Use effective identity for PMs, preferences, staff functions and switched post provenance.
- [X] T029 [US4] Bind mobile notification registration to the device context in app/controllers/user_api_keys_controller.rb and validate it on push delivery. In app/models/team_switch_binding.rb integrate after-commit revocation with role loss, parent invalidation, disablement and reversion. Serialize creation against removal and prevent stale access after re-promotion.
- [X] T030 [US4] Add web/mobile user-menu switching in frontend/discourse/app/components/user-menu/menu.gjs and an application-wide active-team banner and return action in frontend/discourse/app/templates/application.gjs. Refresh identity and clear previous-identity caches on both transitions. Extend the team Sessions serializer and preferences UI to identify the originating manager.

## Phase 7 — US5 · Staff teams and coordinate responses (P2)

**Independent check** — Enroll by domain, promote then demote an owner, read a mention across two personal menus, and compare attribution and recent activity under different roster and topic visibility settings.

- [X] T031 [P] [US5] Cover listing, cursor boundaries, idempotent read, combined counts, membership loss, PM excerpts and delivery-time group address changes in spec/requests/notifications_controller_spec.rb and spec/services/notification_emailer_spec.rb.
- [X] T032 [P] [US5] Exercise roster visibility, restricted posts, unidentified destinations, historical generation after reconversion, revision editor and unknown original writer in spec/serializers/team_account_attribution_spec.rb. Cover ordinary domain enrollment and owner changes through spec/requests/group_team_controller_spec.rb.
- [X] T033 [US5] Extend app/controllers/notifications_controller.rb, config/routes.rb and app/models/notification.rb per data-model.md `Notification.user_id` and `Notification.read state`. Implement stable paginated team listing, shared 204 read and separately aggregated unread total. Reauthorize per request and broadcast member-targeted invalidations for authorized refetch.
- [X] T034 [US5] Add the Team tab and summed badge in frontend/discourse/app/components/user-menu/menu.gjs, including ordinary titles and excerpts for PM notifications. Preserve conversation access rules. Route team mail in app/services/notification_emailer.rb to the current incoming address at delivery and suppress it when absent.
- [X] T035 [US5] Apply historical group roster checks for the actual viewer in app/serializers/post_serializer.rb, revision/history serializers, feeds and post-created/edited integration payloads. Omit individual identity for unknown writers or unverifiable audiences. Render translated writer/avatar and editor in post/history UI starting in frontend/discourse/app/components/post.gjs. Update frontend/discourse/app/models/post.ts and frontend/discourse/type-tests/models/post-test.ts.
- [X] T036 [US5] Complete paginated recent activity, categories, review state and role roster in app/controllers/group_team_controller.rb and frontend/discourse/app/templates/group/team.gjs. Preload writers/avatars, honor roster and per-post visibility, and reuse ordinary group staffing controls, enrollment and GroupHistory. Refresh capabilities after membership changes.

## Phase 8 — Polish and release verification

- [X] T037 [P] Implement the four weekly UTC reports in app/models/concerns/reports/team_accounts.rb and snapshot review settings via app/jobs/scheduled/snapshot_team_review_settings.rb. Follow plan.md for published volume, post-weighted distinct-writer buckets, active-team review percentage and approved-only median latency. Reconcile switched contributions, empty denominators and empty samples in spec/models/report_spec.rb.
- [ ] T038 Run the server, client, system and physical Hub checks in specs/001-team-accounts/quickstart.md, including bounded query counts at 140 members, push eligibility, historical URLs, disable/re-enable, scoped integrations and logs. Run bin/lint --fix on changed files and pnpm lint:types for affected model contracts.
- [ ] T039 Record four partner workflow outcomes and SC-004 observations against specs/001-team-accounts/quickstart.md for the February 22 beta target. After acceptance, verify the planned April 5 Discourse 2027.4 default change in config/site_settings.yml preserves explicit overrides. Track June tickets (at most seven) and July 1 survey results (at least three of four sites) per specs/001-team-accounts/spec.md.

## Dependencies and execution order

Setup → foundation → US1. US2 uses an active pairing. US3 extends US2 submission handling. US4 can start after US2 and proceed alongside US3 if edits to routes and reversion hooks are sequenced. US5 integrates US2 provenance and the US3 Team tab. Merge US4 menu changes before US5 menu integration. Complete all stories before release verification. Independent checks may use seeded prerequisite state.

| Parallel example | Work that can overlap |
| --- | --- |
| Foundation | T002 settings and T003 pairing schema before T004 |
| US1 | T005 lifecycle contracts and T006 credential checks |
| US2 | T012 posting contracts and T013 composer scenarios |
| US3 | T019 review/settings contracts and T020 transactional scenarios |
| US4 | T025 credential contracts and T026 web shift scenarios |
| US5 | T031 notification contracts and T032 disclosure and staffing scenarios |
| Release | T037 reports can proceed alongside preparation for device and partner checks once the story data paths are complete |

## Implementation strategy

Deliver phases 1–3 as the account-continuity MVP. Demonstrate conversion and recovery on the same historical profile before enabling a partner site. Add publishing, editorial review, manager shifts and coordination in independently verified increments. Keep beta opt-in through partner validation. Treat the GA default change and dated outcome measurements as release follow-up.
