---
description: "Implementation checklist for Team Accounts"
---

# Tasks for Team Accounts

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

**Conventions** — Paths in tasks are repository-relative. New paths are proposed implementation destinations. Generate timestamped migrations with Rails using the indicated migration names. Field citations use normalized `Entity.field` names for the corresponding field phrases in [data-model.md](data-model.md). Load the applicable Discourse authoring skills before implementation. Pair server model payload changes with the corresponding frontend Fields interfaces and type tests.

## Phase 1 — Setup

- [X] T001 Add admin-editable enablement and cap settings in `config/site_settings.yml` and descriptions in `config/locales/server.en.yml`. Ship beta off with a cap of ten and use ordinary site setting overrides (FR-015).

## Phase 2 — Foundational prerequisites

- [X] T002 Generate `db/migrate/TIMESTAMP_create_team_account_configurations.rb` and create `app/models/team_account_configuration.rb` and `app/models/team_category.rb`. Implement the following fields as defined in [data-model.md](data-model.md): `TeamAccountConfiguration.user_id`, `TeamAccountConfiguration.group_id`, `TeamAccountConfiguration.review_enabled`, `TeamAccountConfiguration.created_at`, `TeamAccountConfiguration.updated_at`, `TeamAccountConfiguration.reverted_at`, `TeamCategory.team_account_configuration_id`, and `TeamCategory.category_id`. Protect active linked-user and group deletion in `app/models/user.rb` and `app/models/group.rb`.
- [X] T003 Establish current-role and audience predicates in `lib/guardian/team_account_guardian.rb` and include them in `lib/guardian.rb`. Derive `Delegation.membership` and `Delegation.ownership` per [data-model.md](data-model.md) through existing `app/models/group_user.rb` relationships. Check feature and active configuration on delegated requests and compose personal visibility with team permissions.

## Phase 3 — US1 Convert an established account (P1)

**Goal** — Preserve an official identity and retire shared credentials.

**Independent test** — Convert an existing moderator with credentials, active sessions and posts. Verify identity, history and staff presentation, then revert and recover through a verified reset to a new address. Verify failed and conflicting conversions preserve original access.

- [X] T004 [P] [US1] Specify convert and revert HTTP contracts, personal-admin checks, group choices, cap conflicts and disabled cleanup in `spec/requests/admin/team_accounts_controller_spec.rb`.
- [X] T005 [P] [US1] Specify transaction rollback, concurrent cap enforcement, credential/session revocation and verified reversion recovery in `spec/services/team_accounts/lifecycle_spec.rb` and `spec/requests/team_account_authentication_spec.rb`.
- [X] T006 [US1] Implement transactional conversion and reversion in `app/services/team_accounts/convert.rb` and `app/services/team_accounts/revert.rb` using site-level cap serialization per [data-model.md](data-model.md) `TeamAccountConfiguration.user_id` and `TeamAccountConfiguration.group_id`. Validate selected categories and enrollment, exclude ineligible automatic groups, protect the last directly sign-in-capable admin, retain the User, revoke credentials and tokens, assign the group mailbox or placeholder, and audit both transitions in `app/services/staff_action_logger.rb`. Revert via the existing admin recovery flow. US3 and US4 extend this transaction for queue cancellation and switch invalidation respectively.
- [X] T007 [US1] Enforce the persistent direct-login block at issuance and resolution in `lib/auth/default_current_user_provider.rb`, `app/models/user_auth_token.rb` and `app/controllers/session_controller.rb`. Audit and close alternate issuance and credential restoration through password reset, email links, passkeys, API keys, social login and DiscourseConnect entry points identified in the repository. Preserve disabled-team sign-in denial and verified reversion recovery.
- [X] T008 [US1] Wire contract routes and scoped personal integration access in `config/routes.rb`, `app/controllers/admin/team_accounts_controller.rb` and `app/models/api_key_scope.rb`, using strong parameters, ordinary CSRF and the lifecycle services.
- [X] T009 [US1] Add the admin user conversion and recovery workflow via `frontend/discourse/admin/components/team-account-controls.gjs`, `frontend/discourse/admin/templates/admin-user/index.gjs` and `config/locales/client.en.yml`. Prefill a proposed group, show enrollment settings and consequences, select categories, and require explicit conversion confirmation.

## Phase 4 — US2 Publish and maintain team posts (P1)

**Goal** — Create and maintain posts under the team's name while signed in personally.

**Independent test** — Reply as a writer to a personally visible closed topic where the team can reply. Edit a visible team post moved out of scope. Verify team limits, public authorship and explicit failure with draft retained when permission changes.

- [X] T010 [P] [US2] Cover eligible identities, create, authorized raw edit load and update contracts in `spec/requests/team_account_posts_spec.rb`, including scoped integration parity, stale selections, destination visibility, team rate limits and editing rules.
- [X] T011 [P] [US2] Cover Me defaults, topic-specific selection memory, avatar, moved-post editing and draft retention in `frontend/discourse/tests/acceptance/team-account-composer-test.js`.
- [X] T012 [US2] Generate `db/migrate/TIMESTAMP_create_team_post_attributions.rb` and add `app/models/team_post_attribution.rb` and `app/models/team_revision_attribution.rb`. Implement [data-model.md](data-model.md) fields `PostAttribution.post_id`, `PostAttribution.team_account_configuration_id`, `PostAttribution.writer_id`, `RevisionAttribution.post_revision_id` and `RevisionAttribution.editor_id`, including publication query indexes and retention across reversion.
- [X] T013 [US2] Implement actor/author resolution and live create/edit checks in `app/services/team_accounts/posting_context.rb` and `app/controllers/posts_controller.rb`. Add the eligible-identity route and `app/controllers/team_accounts/eligible_controller.rb`. Allow explicit team operations via existing supported API authentication and scopes in `app/models/api_key_scope.rb`.
- [X] T014 [US2] Carry actor and team author through `lib/new_post_manager.rb`, `lib/post_creator.rb`, `lib/post_revisor.rb` and `app/models/reviewable_queued_post.rb`. Preserve normal moderation, team counters, slow mode, notifications, edit locks and grace-period behavior. Write attribution atomically and reauthorize before serving actor/team-bound memoized responses.
- [X] T015 [US2] Add the identity picker in `frontend/discourse/app/components/team-account-picker.gjs` and integrate with `frontend/discourse/app/components/composer-editor.gjs` and `frontend/discourse/app/services/composer.js`. Support Me defaults, browser-local eligible reply choice, server-authorized edit load and localized errors.

## Phase 5 — US3 Approve new team content (P1)

**Goal** — Queue writer submissions and publish once after authorized approval.

**Independent test** — Enable review as manager, submit a topic and reply as writer, reject one and race approvals on the other. Verify one team publication with original attribution, no early notification, and ordinary moderation for direct manager publishing.

- [X] T016 [P] [US3] Specify review list/detail/decision and group settings contracts in `spec/requests/team_account_review_spec.rb` and `spec/requests/team_account_settings_spec.rb`, including API parity, queue counts, departure, toggle-off, cancellation and concurrent approval.
- [X] T017 [P] [US3] Cover review settings, writer pending feedback and reviewer approve/reject in `frontend/discourse/tests/acceptance/team-account-review-test.js`.
- [X] T018 [US3] Generate `db/migrate/TIMESTAMP_create_team_review_submissions.rb` and add `app/models/reviewable_team_post.rb` and `app/models/team_review_submission.rb`. Implement [data-model.md](data-model.md) fields `ReviewSubmission.reviewable_id`, `ReviewSubmission.team_account_configuration_id`, `ReviewSubmission.author_id`, `ReviewSubmission.writer_id`, `ReviewSubmission.topic_id`, `ReviewSubmission.category_id`, `ReviewSubmission.payload`, `ReviewSubmission.decision_actor_id`, `ReviewSubmission.submitted_at`, `ReviewSubmission.decided_at`, `ReviewSubmission.published_at`, `ReviewSubmission.post_id` and `ReviewSubmission.status`.
- [X] T019 [US3] Integrate writer queueing into `lib/new_post_manager.rb` and implement locked decisions in `app/services/team_accounts/decide_submission.rb`. Recheck reviewer authority, original writer visibility and current destination/team eligibility without requiring continued writer membership. Commit publication and terminal state atomically, dispatch side effects after commit, and cancel pending items transactionally in `app/services/team_accounts/revert.rb`.
- [X] T020 [US3] Scope review lists, details, counts and decisions in `app/controllers/reviewables_controller.rb` and `app/models/reviewable_team_post.rb`. Keep generic review events free of attribution and reuse existing review actions and UI.
- [X] T021 [US3] Implement group settings GET/PUT in `app/controllers/group_team_accounts_controller.rb`, `config/routes.rb` and `app/services/team_accounts/update_settings.rb`. Allow current managers and authorized staff to update categories and review through interactive or scoped integration access. Replace categories atomically per [data-model.md](data-model.md) `TeamCategory.category_id` and log review changes in `app/services/staff_action_logger.rb`. Serve the visibility-filtered settings summary and extend the same response for US5.
- [X] T022 [US3] Add the group Team settings view in `frontend/discourse/app/templates/group/team.gjs` and `frontend/discourse/app/routes/group/team.js`, with localized FormKit controls and access governed by current role and group visibility.

## Phase 6 — US4 Work the team inbox (P2)

**Goal** — Let eligible managers handle team PMs and preferences on web and DiscourseHub.

**Independent test** — Switch as manager, reply to a PM, update an ordinary preference and avatar, receive a Hub push and return to the personal account. Verify writer denial and loss of switched access and push after ownership removal.

- [X] T023 [P] [US4] Specify switch/return, expiry, remember-me, session history and role/privilege boundaries in `spec/requests/team_account_sessions_spec.rb`.
- [X] T024 [P] [US4] Specify delivery eligibility and revocation after enqueue in `spec/services/hub_push_notification_pusher_spec.rb` and inbound team-address PM routing in `spec/components/email/receiver_team_account_spec.rb`.
- [X] T025 [US4] Generate `db/migrate/TIMESTAMP_create_team_account_switches.rb` and create `app/models/team_account_switch.rb`. Implement [data-model.md](data-model.md) fields `SwitchedSession.team_account_id`, `SwitchedSession.manager_id`, `SwitchedSession.source_personal_login_id`, `SwitchedSession.binding_id`, `SwitchedSession.expires_at` and `SwitchedSession.revoked_at`, with normal remember-me semantics and the personal cookie principal.
- [X] T026 [US4] Wire switch/return and live revocation in `config/routes.rb`, `app/controllers/session_controller.rb`, `lib/auth/default_current_user_provider.rb`, `app/services/team_accounts/revert.rb` and `app/serializers/user_auth_token_serializer.rb`. Bind access to current ownership and the source login, end binding on return/logout/revocation/disable/reversion, and include the initiator in team session history.
- [X] T027 [US4] Enforce the switched route boundary in `app/controllers/application_controller.rb`, `lib/guardian/team_account_guardian.rb`, `app/controllers/users_controller.rb` and `app/controllers/posts_controller.rb`. Permit team inbox/replies, avatar and ordinary preferences, intersect privileged actions with personal authority, and block personal-account access and credential restoration in switched context.
- [X] T028 [US4] Route new inbound team-address PMs to the preserved User in `lib/email/receiver.rb` with an inbox marker and filter team inbox access in `lib/guardian/team_account_guardian.rb`. Preserve existing team-user PMs and ordinary personal participant access.
- [X] T029 [US4] Deliver team push via current manager device bindings in `app/controllers/user_api_keys_controller.rb` and `app/services/hub_push_notification_pusher.rb`. Recheck role and binding at delivery and reuse existing Hub registration.
- [X] T030 [US4] Surface valid switch state in `app/serializers/current_user_serializer.rb` and add switch/return and a persistent active-team indicator in `frontend/discourse/app/components/team-account-switcher.gjs` and `frontend/discourse/app/components/team-account-banner.gjs`. Integrate into the existing user menu and application shell shared by web and Hub.

## Phase 7 — US5 Staff a team and coordinate its work (P2)

**Goal** — Reuse group staffing and expose shared notifications and private attribution to their permitted audiences.

**Independent test** — Join through existing enrollment and compare Team tab, badges and attribution as writer, manager, staff and outsider. Verify shared reads, PM isolation, group mail routing, loss of access after removal and a 140-member group.

- [X] T031 [P] [US5] Specify notification list/read/count contracts, visibility changes, private metadata isolation and shared read state in `spec/requests/team_account_notifications_spec.rb`.
- [X] T032 [P] [US5] Specify group roster and bounded recent posts, staffing changes, attribution after reversion, and current webhook entitlement on dispatch and redelivery in `spec/requests/team_account_visibility_spec.rb` and `spec/jobs/team_account_webhook_delivery_spec.rb`.
- [X] T033 [US5] Complete the Group Team tab and bounded roster/recent-post responses in `app/controllers/group_team_accounts_controller.rb`, `frontend/discourse/app/templates/group/team.gjs` and `frontend/discourse/app/routes/group/team.js`. Reuse existing group staffing actions/history and apply group, roster, category and per-post visibility.
- [X] T034 [US5] Expose byline and revision attribution in `app/serializers/post_serializer.rb`, `app/serializers/post_revision_serializer.rb` and `frontend/discourse/app/components/team-post-attribution.gjs`. Use `lib/guardian/team_account_guardian.rb` for post-plus-roster visibility, current membership or staff authority and historical configuration rules. Omit delegated details for unattributed posts.
- [X] T035 [US5] Scope paginated notification reads, marks and combined unread counts in `app/services/team_accounts/notifications.rb`, `app/controllers/notifications_controller.rb`, `app/serializers/notification_serializer.rb` and `config/routes.rb`. Apply [data-model.md](data-model.md) fields `TeamNotification.user_id`, `TeamNotification.topic_id`, `TeamNotification.post_id`, `TeamNotification.notification_type` and `TeamNotification.read` to shared rows. Restrict PM rows and metadata to switched managers and publish user-scoped badge invalidations.
- [X] T036 [US5] Add the localized Team notification menu tab and badge integration in `frontend/discourse/app/components/user-menu/team-notifications-list.gjs` and `frontend/discourse/app/components/user-menu/menu.gjs`. Re-fetch scoped counts after shared reads and eligibility changes.
- [X] T037 [US5] Resolve the eligible team mailbox at delivery in `app/jobs/regular/user_email.rb` and `app/mailers/user_notifications.rb`. Use the first valid incoming group mailbox and suppress team notification email when it is absent.
- [X] T038 [US5] Preserve public webhook payloads and internal event-time attribution references in `app/models/web_hook.rb` and `app/models/web_hook_event.rb`. Add explicit endpoint opt-in in `app/controllers/admin/web_hooks_controller.rb` and enrich only for a currently entitled personal principal in `app/jobs/regular/emit_web_hook_event.rb` and `app/jobs/scheduled/redeliver_web_hook_events.rb`. Cover create, edit and corresponding topic events and protect delivery history.
- [X] T039 [US5] Add the four staff aggregates in `app/models/concerns/reports/team_accounts.rb`, wire them into `app/models/report.rb` and localize them in `config/locales/server.en.yml`. Use publication weeks, distinct writers per team, active-team review share and median submission-to-approval time per research; reconcile with fixtures in `spec/models/team_account_reports_spec.rb`.

## Phase 8 — Polish and cross-cutting verification

- [ ] T040 Run the request, RSpec, QUnit, DiscourseHub device, 140-member, mail and webhook checks in `specs/001-team-accounts/quickstart.md`. Verify locale entries, Fields/type tests, bounded queries and all four reports. Run `bin/lint --fix` on the changed implementation files.
- [ ] T041 Record and verify rollout operations in `specs/001-team-accounts/quickstart.md`. Opt in the four specified sites for the February 22, 2027 beta. Schedule the default-on change in `config/site_settings.yml` for April 5, 2027 and verify explicit overrides persist. Record first-reply usability results and the July 1 survey and support measurement procedure using the specified reporting windows.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3. US4 starts after US1. US4's switched posting integration follows US2 because both touch the posts controller. US5 uses US2 attribution, US3 group settings, and US4's switched inbox boundary. Final verification follows all stories. Within each story, write the listed checks first, then land schema, services, interfaces and UI in dependency order.

## Parallel execution examples

- **US1** — Lifecycle request-contract specs and credential/transaction specs can be written together.
- **US2** — Server contract specs and the composer acceptance test can be written together.
- **US3** — Review/settings request specs and the browser review acceptance test can be written together.
- **US4** — Switch contract specs and delivery/inbound mail specs can be written together.
- **US5** — Notification contract specs and visibility/webhook specs can be written together.

## Implementation strategy

Deliver Setup, Foundation and US1 for the first independently testable increment. Validate conversion, unchanged public identity, credential revocation and reversion before extending to delegated publishing. Add US2 and US3 for the initial publishing workflow, then complete inbox and staffing/coordination. Run the cross-story quickstart before rollout.

## Implementation follow-up

- Local verification covered conversion and recovery, concurrent provisioning and approval, delegated posting and editing, review, session switching, a 140-member roster, notifications, inbound mail, Hub delivery authorization, webhook redelivery, and the four reports.
- The DiscourseHub device check in T040 requires a device connected to a reachable test site.
- The February beta opt-ins, April release default change, first-reply observations, and July survey and support metrics in T041 require the design-partner sites, participants, or data. The rollout procedure is in [quickstart.md](quickstart.md).
