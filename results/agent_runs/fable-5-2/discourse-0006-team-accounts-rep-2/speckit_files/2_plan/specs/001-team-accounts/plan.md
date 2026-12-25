# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn an existing account into a **team account**: nobody can sign in to it directly, and the people in one linked group use it from their own logins. Group owners are managers, other members are writers. Members post and edit *as the team* in chosen categories; managers can *switch* their session into the account; a team can require manager approval before anything a writer submits is published; who actually wrote each post is recorded and shown only to the team's managers and site staff.

Technical approach, built in Discourse core (Rails + Ember), details in [research.md](./research.md):

- **A `team_accounts` row is the lock.** Its existence — not the feature setting — makes the account unreachable. Conversion removes every credential; in addition the session-creation and request-authentication choke points refuse a team account outright, so credentials created later by any path do not work either.
- **Switching reuses the impersonation shape, not a new session.** A nullable column on the manager's own session token names the team account; the token resolves to the team account only while a check passes on every request. Switch-back, session lifetime, and immediate loss of access on demotion all follow from the structure.
- **Acting as the team is one parameter on three existing endpoints**, handed to dedicated services that check the person's current role and own visibility, let the team account's permission decide *where* a post may go, and run the content pipeline with a guardian clamped to the lesser of the two accounts' staff powers.
- **The public author and editor are always the team account by construction.** The writer lives only in two new authorship tables, written by a model-level hook and exposed through guarded serializer attributes.
- **Review before publish** adds two reviewable types to the existing review queue, visible to that team's managers and staff only.
- **Team notifications** reuse the existing owner-and-viewer notification feed so a member sees only what they could see as themselves.

## Technical Context

**Language/Version**: Ruby 4.0.7 (backend); JavaScript/TypeScript 7.1-dev on Node ≥ 22.22 (frontend)

**Primary Dependencies**: Rails with ActiveRecord migrations `[8.0]`; ActiveModel Serializers 0.8; Sidekiq 7.3; MessageBus 5.1; Discourse `Service::Base` service framework; Ember 7.3 with Glimmer `.gjs` components; the repository's ui-kit (`d-*`) and FormKit. Package managers: `bundle`, `pnpm` 12. The JSON:API Kit is **not** used or modified ([research.md](./research.md) R3).

**Storage**: PostgreSQL (five new tables, one added nullable column, no destructive changes); Redis for rate limiters and MessageBus

**Testing**: RSpec (`bin/rspec`: model, service, request, lib, job specs; Capybara/Playwright system specs); QUnit (`bin/qunit`: component and acceptance tests); `pnpm lint:types` for typed frontend models; `bin/lint`

**Target Platform**: Linux server (Discourse web application); modern browsers; the mobile app through its existing webview and user-API-key connection flow

**Project Type**: Web application — one Rails backend and one Ember frontend in a single repository

**Performance Goals**: No additional database query on requests from ordinary sessions (the switch state is a column on the token row already loaded). At most one indexed lookup on `team_accounts` for API-key requests and sign-in attempts. Topic pages load attribution in one query per page, and only for viewers who could see any. No measurable change to post creation for non-team posts beyond one indexed existence check.

**Constraints**:

- Zero-downtime deploys: migrations additive and pre-deploy only; no application code or data rows in migrations (`.skills/discourse-migration`).
- Authorization is evaluated on the server at the time of each action from current group membership; nothing cached per session or trusted from the client (FR-015).
- The feature setting never affects whether a team account can be signed in to (FR-011).
- The writer must not appear on any community-facing surface (FR-039); this is achieved by never making the writer the author or editor, not by filtering output.
- No changes under `lib/json_api_kit/`, `app/controllers/json_api_kit/`, or the other paths listed for the Kit in `CODEOWNERS`.

**Scale/Scope**: Up to `max_team_accounts` (default 10) teams per site; team size unbounded (group size). Eight user stories, 41 functional requirements. Roughly: 6 migrations, 5 models, 1 guardian module, ~12 services, 5 controllers, changes to ~25 existing backend files on authentication, posting, review, notification and email paths, ~15 new frontend components/routes and changes to ~12 existing ones.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it imposes no gates. Until a constitution is ratified, the binding project rules are those in `CLAUDE.md` / `AGENTS.md`; they are used as the gates here.

| # | Gate (source: `CLAUDE.md`) | Pre-research | Post-design | How the design meets it |
|---|---|---|---|---|
| G1 | JSON:API Kit framework is not changed without its owner's approval | PASS | PASS | Not used or modified; conventional controllers ([research.md](./research.md) R3). Any later need stops and goes to `@discourse/dev-xp`. |
| G2 | Business logic lives in `Service::Base` services, not controllers | PASS | PASS | Every state change is a service under `app/services/team_accounts/`. |
| G3 | Authorization through Guardian; state changes via POST/PUT/DELETE with CSRF | PASS | PASS | `lib/guardian/team_account_guardian.rb`; service policies call it; [contracts/authorization.md](./contracts/authorization.md). |
| G4 | Migrations follow the migration skill (generated, additive, no app code, no rows) | PASS | PASS | [data-model.md](./data-model.md): new tables and one nullable column only. |
| G5 | HTTP status conventions (204 / 200 / 201) | PASS | PASS | [contracts/http-api.md](./contracts/http-api.md). |
| G6 | Frontend built from ui-kit primitives and FormKit; BEM; translatable sentence-case strings; no empty backing classes | PASS | PASS | [contracts/client-payloads.md](./contracts/client-payloads.md) UI table; [research.md](./research.md) R17. |
| G7 | Serializer changes update the model's `Fields` interface and type test | PASS | PASS | Listed per attribute in [contracts/client-payloads.md](./contracts/client-payloads.md). |
| G8 | Input validated server-side; no reliance on client-only checks | PASS | PASS | Parameter allowlist for acting-as; roles re-read per action. |
| G9 | N+1 avoided; bulk operations for bulk changes | PASS | PASS | Batched authorship preload; `update_all` for clearing switches and revoking connections. |
| G10 | Tests written with the repository's RSpec and QUnit skills; `bin/lint --fix` before hand-off | PASS | PASS | [quickstart.md](./quickstart.md); required negative tests in the authorization contract. |
| G11 | Comments explain why, are terse; core comments do not name plugins | PASS | PASS | Applies at implementation; no design impact. |
| G12 | Knowledge persisted for all developers | PASS | PASS | Decisions are in `research.md`; a developer guide page for the feature is part of the work (see Project Structure). |

No violations. Complexity Tracking is empty.

**Unresolved clarifications**: none. Nothing in Technical Context is marked NEEDS CLARIFICATION. Twelve judgement calls made without a reviewer are listed under "Decisions needing confirmation" in [research.md](./research.md); they do not block planning.

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md          # endpoints, parameters, status codes
│   ├── authorization.md     # who may do what; required negative tests
│   └── client-payloads.md   # serializer additions and UI surfaces
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`; existing files that change are marked `~`.

```text
db/migrate/
├── + <ts>_create_team_accounts.rb
├── + <ts>_create_team_account_categories.rb
├── + <ts>_add_team_account_user_id_to_user_auth_tokens.rb
├── + <ts>_create_team_account_switches.rb
├── + <ts>_create_team_app_connections.rb
└── + <ts>_create_team_post_authorships.rb          # both authorship tables

config/
├── ~ site_settings.yml                             # enable_team_accounts, max_team_accounts, per-person limits
├── ~ routes.rb                                     # /team-accounts/*, /admin/team-accounts, /admin/users/:id/team-account
└── locales/ ~ server.en.yml, ~ client.en.yml

app/models/
├── + team_account.rb                               # incl. switch_target_for(token)
├── + team_account_category.rb
├── + team_account_switch.rb
├── + team_app_connection.rb
├── + team_post_authorship.rb
├── + team_post_revision_authorship.rb
├── + reviewable_team_post.rb
├── + reviewable_team_post_edit.rb
├── ~ user.rb                                       # has_one :team_account, team_account?, directly_accessible scope, destroy guard
├── ~ group.rb                                      # has_one :team_account, enrolment validation, destroy guard
├── ~ user_auth_token.rb                            # #user resolves a valid switch; generate! refuses; for_device_list
├── ~ user_api_key.rb                               # connection validity; push client filtering
├── ~ post.rb, ~ post_revision.rb                   # authorship hook (concern below)
├── ~ reviewable.rb                                 # types; viewable_by for team managers
├── ~ user_history.rb                               # five actions
├── ~ notification.rb                               # team ping after commit
└── concerns/ + team_authorship_recording.rb

app/queries/
└── + team_accounts/notification_feed.rb            # wraps Notification::Feed with the member rule

app/services/team_accounts/
├── + preview_conversion.rb
├── + convert.rb
├── + revert.rb
├── + recover.rb
├── + update.rb                                     # review setting, categories
├── + create_post.rb
├── + edit_post.rb                                  # post and topic fields
├── + switch.rb
├── + switch_back.rb
├── + create_app_connection.rb
├── + mark_notifications_read.rb
└── + membership.rb                                 # role lookup used by guardian and services
app/services/
├── ~ staff_action_logger.rb
├── ~ user_anonymizer.rb, ~ user_merger.rb, ~ user_destroyer.rb
├── ~ notification_emailer.rb                       # routing to the group's incoming address
└── ~ email_login_code/verify.rb, ~ email_login_code/request.rb

app/controllers/
├── + team_accounts_controller.rb                   # show, update, posts, held_items
├── + team_accounts/switches_controller.rb          # create, destroy
├── + team_accounts/notifications_controller.rb     # index, totals, mark_read
├── + admin/team_accounts_controller.rb             # index, switches
├── + admin/user_team_accounts_controller.rb        # preview, create, destroy, recovery
├── ~ posts_controller.rb                           # hand-off on as_team_account_id (create, update)
├── ~ topics_controller.rb                          # hand-off on as_team_account_id (update)
├── ~ session_controller.rb                         # directly_accessible lookups; switched logout
├── ~ users_controller.rb                           # login/reset lookups; switched-session refusals; revoke_auth_token
├── ~ users/omniauth_callbacks_controller.rb
├── ~ user_api_keys_controller.rb                   # app connection branch, scope reduction
├── ~ mcp_oauth_authorizations_controller.rb, ~ calendar_subscriptions_controller.rb, ~ push_notification_controller.rb
└── ~ admin/users_controller.rb, ~ admin/groups_controller.rb

app/serializers/
├── + team_account_serializer.rb, + admin_team_account_serializer.rb
├── + team_account_switch_serializer.rb, + team_post_serializer.rb, + team_held_item_serializer.rb
├── + reviewable_team_post_serializer.rb, + reviewable_team_post_edit_serializer.rb
└── ~ current_user_serializer.rb, ~ post_serializer.rb, ~ post_revision_serializer.rb,
    ~ user_auth_token_serializer.rb, ~ group_show_serializer.rb, ~ admin_detailed_user_serializer.rb,
    ~ new_post_result_serializer.rb

app/jobs/regular/
├── ~ user_email.rb                                 # skip rule for team accounts; routed notifications
└── ~ send_email_login_code.rb, ~ send_session_confirmation_code.rb, ~ suspicious_login.rb

lib/
├── + guardian/team_account_guardian.rb
├── + team_accounts/writer_guardian.rb              # clamped guardian
├── ~ guardian.rb, ~ guardian/user_guardian.rb, ~ guardian/group_guardian.rb, ~ guardian/post_guardian.rb
├── ~ auth/default_current_user_provider.rb         # team-account refusal; switch state; shared-session binding; app connections
├── ~ current_user.rb
├── ~ post_revisor.rb                               # new version when the writer changes
├── ~ post_creator.rb, ~ new_post_manager.rb        # team_writer option; payload carry-through
├── ~ topic_view.rb                                 # batched authorship load
├── ~ email/receiver.rb                             # own-outgoing-mail and team-sender rejection
├── ~ group_destroyer.rb, ~ group_updater.rb
└── ~ email_updater.rb

frontend/discourse/app/
├── components/
│   ├── + composer/team-author-chooser.gjs
│   ├── + post/meta-data/team-writer.gjs
│   ├── + team-account-notice.gjs                   # switched banner
│   ├── + user-menu/team-notifications-list.js
│   ├── + group/team-settings-form.gjs, + group/team-recent-posts.gjs, + group/team-held-items.gjs
│   ├── + reviewable/team-post.gjs, + reviewable/team-post-edit.gjs
│   ├── ~ composer-container.gjs, ~ composer-action-title.gjs
│   ├── ~ post/meta-data.gjs, ~ post/menu/buttons/edit.gjs
│   ├── ~ user-menu/menu.gjs, ~ user-menu/profile-tab-content.gjs
│   ├── ~ glimmer-site-header.gjs
│   └── ~ modal/history.gjs (revision "written by"), ~ modal/auth-token.gjs
├── models/ ~ composer.ts, ~ post.ts, ~ user.ts, ~ group.ts
├── services/ ~ composer.js
├── lib/ + reviewable-types/team-post.js, + reviewable-types/team-post-edit.js, ~ reviewable-types-manager.js
├── routes/ + group/team.js, ~ app-route-map.js
├── controllers/ ~ group.js, ~ preferences/security.js
└── templates/ + group/team.gjs, ~ preferences/security.gjs

frontend/discourse/admin/
├── components/ + modal/convert-to-team-account.gjs, + modal/recover-team-account.gjs
├── templates/ ~ admin-user/index.gjs, + admin-team-accounts.gjs
├── controllers/ ~ admin-user/index.js
├── routes/ + admin-team-accounts.js
└── models/ ~ admin-user.ts

app/assets/stylesheets/common/
└── + components/team-accounts.scss                 # BEM blocks for the new components (imported from the directory's index)

plugins/discourse-presence/                          # ~ only if needed so the composer can suppress reply presence

spec/
├── fabricators/ + team_account_fabricator.rb
├── models/ + team_account_spec.rb, + team_post_authorship_spec.rb, + reviewable_team_post_spec.rb, + reviewable_team_post_edit_spec.rb
├── services/team_accounts/ + *_spec.rb
├── lib/ + guardian/team_account_guardian_spec.rb, ~ auth/default_current_user_provider_spec.rb, ~ post_revisor_spec.rb, ~ email/receiver_spec.rb
├── requests/team_accounts/ + direct_access_spec.rb, + acting_spec.rb, + switching_spec.rb, + notifications_spec.rb, + attribution_spec.rb, + team_page_spec.rb
├── requests/admin/ + team_accounts_controller_spec.rb, + user_team_accounts_controller_spec.rb
├── jobs/ ~ user_email_spec.rb
└── system/team_accounts/ + convert_spec.rb, + post_as_team_spec.rb, + switch_spec.rb, + review_spec.rb, + page_objects/

frontend/discourse/tests/
├── integration/components/ + composer/team-author-chooser-test.gjs, + post/team-writer-test.gjs, + team-account-notice-test.gjs
└── acceptance/ + team-account-composer-test.js, + team-account-user-menu-test.js

docs/developer-guides/docs/03-code-internals/
└── + NN-team-accounts.md                           # how the lock, switch and acting-as checks work; what new login paths must call
```

**Structure Decision**: The feature is built in Discourse core, in the existing single-repository web application layout: Rails backend under `app/`, `lib/`, `config/`, `db/`; Ember frontend under `frontend/discourse/app` and `frontend/discourse/admin`; RSpec under `spec/` and QUnit under `frontend/discourse/tests`. New backend code is namespaced `TeamAccounts::` (services, controllers, query) with top-level models prefixed `Team…`, matching how core names comparable features. No new top-level directory, package or plugin is introduced. File names above are the intended layout; `/speckit-tasks` may split or merge files, but the directories and the namespace are fixed.

## Design notes for task generation

These carry the ordering and the non-obvious obligations from research into `/speckit-tasks`.

**Suggested build order** (each step is independently testable):

1. **Foundation** — settings, migrations, models, `Membership`, guardian module, fabricator.
2. **US1 Convert** — preview/convert services, credential removal, choke-point refusals in `log_on_user`, `UserAuthToken.generate!`, the provider, `can_issue_independent_credentials?`; `directly_accessible` lookups; email job skip; delete/merge/anonymise/group guards; admin UI; logging.
3. **US2 Post as team** — hand-off in `PostsController#create`, `CreatePost`, clamped guardian, per-person limits, authorship hook, serializer attributes, composer chooser.
4. **US3 Edit as team** — hand-off in `PostsController#update` and `TopicsController#update`, `EditPost`, revisor change, revision authorship, Edit button, history modal.
5. **US4 Switch** — token column and resolution, `Switch`/`SwitchBack`, switch records, refusals while switched, session list, banner and menu entry, app connection and push filtering.
6. **US5 Review** — reviewable types, `viewable_by` and counts, approve/reject, held-items view, queue UI, Team tab toggle.
7. **US6 Notifications** — feed query, endpoints, MessageBus ping, user-menu tab, routed email, receiver guards.
8. **US7 Team page and attribution polish** — Team tab, recent posts, leak-matrix spec.
9. **US8 Revert and recover** — services, admin UI, held-item rejection.
10. **Cross-cutting** — feature-off behaviour, admin report for SC-011, developer guide page, lint.

**Obligations that are easy to miss**:

- The provider's final safeguard must fall back to the manager's own account, not to "signed out", when a switch becomes invalid ([research.md](./research.md) R4).
- `SessionController#destroy` and "log out all sessions" must not act on the team account's other managers.
- Server-side push must re-check app connections; there is no request to trigger the per-use check ([research.md](./research.md) R12).
- Site-queued team posts (`ReviewableQueuedPost`) must carry the writer through approval without exposing it in that reviewable's payload ([research.md](./research.md) R8).
- `ReviewableTeamPostEdit` must leave `target` empty because of the unique index on `(type, target_id)` ([data-model.md](./data-model.md) §8).
- The composer must not announce reply presence, and must render the optimistic post as the team, when a team is selected ([research.md](./research.md) R9).
- Verify during implementation that no non-staff serializer exposes `uploads.user_id` for uploads attached to team posts.
- Re-check the next free `UserHistory.actions` ids before adding the five actions.
- Any new sign-in or credential path added to the codebase later must look users up through `User.directly_accessible` and is in any case stopped by the choke points; the developer guide page states this.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations; nothing to justify.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| — | — | — |
