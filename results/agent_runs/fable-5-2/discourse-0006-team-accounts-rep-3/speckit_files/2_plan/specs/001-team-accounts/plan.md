# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Team Accounts turns an existing account into a shared official account. Members of its team group (writers) post and edit as it from their own login; owners of the group (managers) can also switch into it, approve queued posts and change team settings. Readers see only the team account; the team and staff can see who wrote what.

Technical approach, in one paragraph per concern (details and alternatives in [research.md](./research.md)):

- **Identity**: a `team_accounts` row links one user to one group. Roles are computed from `group_users` on every action; nothing about roles is stored or cached.
- **No standing access to the team account**: conversion removes every credential under the account's credential lock; `log_on_user` and a model-level guard on every credential table refuse to create new ones, whatever route asks. This does not depend on the feature flag.
- **Posting and editing as the team**: the existing `POST /posts` and `PUT /posts/:id` take `as_team_account_id`. Its presence routes the whole request to a dedicated service with a parameter allowlist. The service checks the person's role and that the person can see the place as themselves, then runs the normal creation/revision pipeline with the team account as author, so the team account's own permissions, limits and content rules apply.
- **Attribution**: the person is stored only in two new tables. Posts, revisions and "last editor" hold the team account, so no existing public surface can reveal the writer. `PostCreator` and `PostRevisor` refuse to act for a team account when no person is known.
- **Switching**: a pointer on the manager's own session token, resolved and re-validated on every request. There is never a session owned by the team account, so losing the role, logging out, or having sessions revoked ends the switch with no extra bookkeeping.
- **Review before publish**: a `ReviewableTeamPost` type in the existing review queue with its own visibility (managers and staff) and actions (approve, reject), re-checked at approval time.
- **Team notifications**: the existing viewer-aware `Notification::Feed`, narrowed for writers.

## Technical Context

**Language/Version**: Ruby 4.0 (`Gemfile`: `~> 4.0.0`, lockfile 4.0.7); JavaScript/TypeScript on Node `^22.22 || ^24.13 || >=26` with Ember 7.3 (Glimmer `.gjs`/`.gts`)

**Primary Dependencies**: Ruby on Rails (version pinned in `Gemfile.lock`), ActiveModelSerializers, Sidekiq 7, MessageBus, the in-repo service framework (`Service::Base`), Guardian permission modules; frontend ui-kit (`frontend/discourse/app/ui-kit`), FormKit, select-kit, WarpDrive-backed models where already converted. No new gem or npm dependency.

**Storage**: PostgreSQL (four new tables, three new columns on existing tables — see [data-model.md](./data-model.md)); Redis only through existing `RateLimiter` and MessageBus.

**Testing**: RSpec (`bin/rspec`: model, guardian, service, request and system specs with fabricators and page objects); QUnit (`bin/qunit`: unit, integration, acceptance); compile-time type tests in `frontend/discourse/type-tests`; `bin/lint`.

**Target Platform**: Linux server (Rails app + Sidekiq) serving the Ember web client on desktop and mobile browsers, and the mobile app through the same web client plus the user-API-key connection.

**Project Type**: Web application — Rails monolith backend with an Ember frontend in the same repository. The feature is built in core, not as a plugin (research R1).

**Performance Goals**: No added query on anonymous or ordinary page views. Role check = one unique-index lookup on `group_users` plus one on `team_accounts`. Switched sessions add at most two indexed queries per request. Topic pages add one attribution query per page, only for staff and users with a team role. Current-user bootstrap adds one query, skipped when the feature is off.

**Constraints**: Every team action re-checks the role at the time of the action (FR-013). Refusals must not reveal whether an account is a team account (FR-023). The writer must not reach anyone outside the team and staff through any surface (FR-050). Turning the feature off must not reopen converted accounts. Migrations must be safe on large `user_auth_tokens`, `user_api_keys` and `posts` tables (nullable columns, no rewrites, indexes created concurrently). No change to the JSON:API Kit.

**Scale/Scope**: Up to `max_team_accounts` (default 10) teams per site; no cap on writers (a 140-member team group behaves like a 5-member one); about 9 user stories, 56 functional requirements; roughly 4 tables, 9 services, 1 reviewable type, 3 controllers, 2 controller extensions, 12 frontend components/routes.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it contains placeholder principle names and no ratified principles, so it defines no gates. Nobody was available to ratify one, and creating it is the separate `/speckit-constitution` step. The gates below are therefore taken from the repository's binding engineering rules in `CLAUDE.md` (research R26). If a constitution is ratified later, this section must be re-evaluated against it.

| # | Gate (source: `CLAUDE.md`) | Pre-research | Post-design | Evidence |
|---|----------------------------|--------------|-------------|----------|
| G1 | Business logic lives in service objects (`Service::Base`), not controllers | PASS | PASS | Nine services under `app/services/team_account/`; controllers only dispatch ([contracts/services-and-permissions.md](./contracts/services-and-permissions.md)) |
| G2 | Authorization through Guardian; state changes via POST/PUT/DELETE with CSRF; validate on the server; strong parameters | PASS | PASS | `TeamAccountGuardian`; service contracts with parameter allowlists; no state change on GET |
| G3 | JSON:API Kit is not changed without its owner's approval | PASS | PASS | No Kit file is touched and no Kit resource is added (research R24) |
| G4 | Migrations follow the `discourse-migration` skill | PASS | PASS | Additive only; nullable columns; skill must be loaded before any migration is written |
| G5 | Database performance: no N+1, indexed lookups, bulk operations | PASS | PASS | Indexes listed in data-model.md; attribution preload per page; bulk pointer clearing on revert |
| G6 | UI from ui-kit primitives, FormKit for forms, BEM CSS, translatable sentence-case strings, no empty backing classes | PASS | PASS | [contracts/ui.md](./contracts/ui.md) |
| G7 | Platform-level frontend code is typed; model `Fields` interfaces and type tests change with the server payload | PASS | PASS | `composer.ts`, `user.ts`, post and admin-user models and their type tests are in the structure below |
| G8 | Tests written with the RSpec and QUnit skills | PASS | PASS | Test layout below; security matrix in [quickstart.md](./quickstart.md) |
| G9 | HTTP status conventions (204 for no-content success, 201 for creation, 200 with data) | PASS | PASS | [contracts/http-api.md](./contracts/http-api.md) |
| G10 | Security: escaped output, no client-only checks, scope limiting | PASS | PASS | All rules enforced server-side; UI is a convenience layer |
| G11 | Core comments/docs do not name plugins or libraries; comments explain why | PASS | PASS | The one plugin change (chat, research R25) is made inside that plugin |
| G12 | Knowledge is persisted for all developers | PASS | PASS | Design lives in `specs/001-team-accounts/`; a developer guide page is planned under `docs/developer-guides/` |

No violations. Complexity Tracking is empty.

**Decisions made without an answer available** (recorded in research.md, to confirm before implementation): R4 (switching uses a session-token pointer and not the anonymous-mode exchange named in the spec's Dependencies), R25 (chat is unavailable to team accounts in this release). The twelve spec-level departures from the PRD (D1–D12) are carried into this plan unchanged.

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md
│   ├── services-and-permissions.md
│   └── ui.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`; existing files that change are marked `~`.

```text
app/
├── models/
│   ├── team_account.rb                         +  link, role_for, scopes
│   ├── team_account_category.rb                +
│   ├── team_post_attribution.rb                +
│   ├── team_post_edit_attribution.rb           +
│   ├── reviewable_team_post.rb                 +  STI subtype of ReviewableQueuedPost
│   ├── concerns/team_account_credential_guard.rb  +
│   ├── concerns/reports/team_*.rb              +  four reports (FR-056)
│   ├── user.rb                                 ~  has_one :team_account, team_switch_manager, placeholder email, admin guard
│   ├── group.rb                                ~  has_one :team_account, public_admission + destroy guards
│   ├── user_auth_token.rb                      ~  switch pointer resolution, device list, generate! guard
│   ├── user_api_key.rb                         ~  team manager binding and scope allowlist
│   ├── user_password.rb, user_email.rb, user_second_factor.rb, user_security_key.rb,
│   │   user_associated_account.rb, single_sign_on_record.rb, email_token.rb,
│   │   email_change_request.rb, api_key.rb, mcp_oauth_authorization.rb, anonymous_user.rb
│   │                                           ~  include the credential guard
│   ├── reviewable.rb                           ~  viewable_by branch for team items
│   ├── user_history.rb                         ~  six new actions
│   └── web_hook.rb                             ~  include_team_writer
├── services/
│   ├── team_account/
│   │   ├── convert.rb                          +
│   │   ├── revert.rb                           +
│   │   ├── create_post.rb                      +
│   │   ├── revise_post.rb                      +
│   │   ├── switch.rb                           +
│   │   ├── switch_back.rb                      +
│   │   ├── update_settings.rb                  +
│   │   ├── list_notifications.rb               +
│   │   └── mark_notifications_read.rb          +
│   ├── staff_action_logger.rb                  ~  new log methods, manager in details while switched
│   ├── user_anonymizer.rb, user_destroyer.rb, user_merger.rb   ~  refuse team accounts
│   └── notification_emailer.rb                 ~  skip team accounts
├── controllers/
│   ├── team_accounts_controller.rb             +  switch, notifications, settings
│   ├── admin/team_accounts_controller.rb       +  preview, convert, revert
│   ├── posts_controller.rb                     ~  key-presence dispatch to the team services
│   ├── groups_controller.rb                    ~  team page action
│   ├── user_api_keys_controller.rb             ~  team app connection
│   ├── session_controller.rb, users_controller.rb,
│   │   users/omniauth_callbacks_controller.rb  ~  generic refusal for team accounts, FR-039
│   └── application_controller.rb               ~  second-factor redirect exemption, team_switch_ended handling
├── serializers/
│   ├── team_account_serializer.rb, basic_team_account_serializer.rb,
│   │   reviewable_team_post_serializer.rb      +
│   ├── post_serializer.rb                      ~  team_writer, can_edit_as_team
│   ├── post_revision_serializer.rb             ~  team_editor
│   ├── web_hook_post_serializer.rb             ~  always excludes the writer
│   ├── current_user_serializer.rb              ~  team_accounts, team_switch
│   ├── user_auth_token_serializer.rb           ~  switched_by_username
│   └── admin_detailed_user_serializer.rb, group_show_serializer.rb, web hook serializer  ~
├── queries/notification/feed.rb                ~  writer narrowing (topic required, no personal messages)
└── jobs/regular/emit_web_hook_event.rb         ~  add writer for entitled hooks only

lib/
├── guardian.rb                                 ~  include TeamAccountGuardian, review-queue visibility
├── guardian/team_account_guardian.rb           +
├── guardian/user_guardian.rb, post_guardian.rb ~  credential, delete/anonymise/merge, username/email guards
├── auth/default_current_user_provider.rb       ~  log_on_user guard, API key guards, strict-logout while switched
├── current_user.rb                             ~  with_authenticated_session refuses team accounts
├── post_creator.rb                             ~  fail-closed attribution
├── post_revisor.rb                             ~  fail-closed edit attribution, forced revision
├── new_post_manager.rb                         ~  ReviewableTeamPost, team review check after site rules
├── topic_view.rb                               ~  attribution preload, writer's own pending team posts
└── email/receiver.rb                           ~  reject team-account senders

config/
├── site_settings.yml                           ~  enable_team_accounts, max_team_accounts
├── routes.rb                                   ~
└── locales/server.en.yml, client.en.yml        ~

db/migrate/                                     +  create_team_accounts, create_team_account_categories,
                                                   create_team_post_attributions, create_team_post_edit_attributions,
                                                   add_team_switch_to_user_auth_tokens,
                                                   add_team_manager_to_user_api_keys,
                                                   add_include_team_writer_to_web_hooks

plugins/chat/lib/chat/guardian_extensions.rb    ~  can_chat? false for team accounts (research R25)

frontend/discourse/app/
├── models/composer.ts                          ~  postAsTeamId, serialized on create and edit
├── models/user.ts, models/post.ts              ~  Fields interfaces for the new attributes
├── components/composer/author-picker.gjs       +
├── components/team-switch-notice.gjs           +  banner, mounted beside the impersonation notice
├── components/glimmer-site-header.gjs          ~
├── components/post/team-writer.gjs             +  "written by" line
├── components/post/menu*                       ~  Edit when can_edit || can_edit_as_team
├── components/user-menu/menu.gjs               ~  Team tab
├── components/user-menu/team-notifications-list.js      +
├── components/user-menu/profile-tab-content.gjs         ~  Switch to @Team
├── components/reviewable-team-post.gjs (review item)    +
├── components/group/team-settings-form.gjs     +  FormKit
├── routes/group/team.js, templates/group/team.gjs       +
├── templates/group.gjs, routes (router map)    ~  Team tab link
├── lib/team-accounts.js                        +  picker eligibility, per-topic last choice
└── styles (BEM blocks for picker, banner, writer line, team page)  +

frontend/discourse/admin/
├── components/modal/convert-to-team-account.gjs  +  two-step FormKit modal
├── components/admin-user-team-account.gjs        +  team section, revert
├── templates/admin-user/index.gjs, controllers/admin-user/index.js, models/admin-user.ts  ~
└── web hook form component                       ~  include_team_writer checkbox

spec/
├── fabricators/team_account_fabricator.rb      +
├── models/team_account_spec.rb, reviewable_team_post_spec.rb,
│   concerns/team_account_credential_guard_spec.rb       +
├── lib/guardian/team_account_guardian_spec.rb  +
├── services/team_account/*_spec.rb             +
├── requests/team_accounts_controller_spec.rb, admin/team_accounts_controller_spec.rb  +
├── requests/team_accounts/                     +  security matrix (see quickstart.md)
│   ├── sign_in_refused_spec.rb
│   ├── membership_enforcement_spec.rb
│   ├── review_bypass_spec.rb
│   ├── attribution_visibility_spec.rb
│   └── privilege_boundary_spec.rb
├── system/team_accounts/                       +  convert, post, edit, switch, review, team tab, revert
├── system/page_objects/                        +  team picker, switch banner, team page
└── existing specs for every `~` file above     ~

frontend/discourse/tests/
├── integration/components/composer/author-picker-test.gjs,
│   team-switch-notice-test.gjs, post/team-writer-test.gjs,
│   user-menu/team-notifications-list-test.gjs  +
├── acceptance/team-accounts-*-test.js          +
└── unit/lib/team-accounts-test.js              +
frontend/discourse/type-tests/models/           ~  user, post, composer

docs/developer-guides/docs/03-code-internals/   +  one page: how team accounts are enforced (for plugin and core authors)
```

**Structure Decision**: The repository is a Rails monolith with an Ember frontend in `frontend/discourse/`. The feature is added to core following the existing layout: models and concerns in `app/models`, one service per action in `app/services/team_account/` (the same nesting as `app/services/user/`), a Guardian module in `lib/guardian/`, conventional controllers, and Glimmer components next to the features they extend. Changes to the session provider, `PostCreator`, `PostRevisor`, `NewPostManager` and `Reviewable` are made in place because those are the chokepoints that make the rules hold on every route.

### Suggested build order (input for `/speckit-tasks`)

The order follows the spec's priorities and keeps each slice independently testable.

1. **Foundation** — settings; `team_accounts`, categories and attribution tables; `TeamAccount` with `role_for`; `TeamAccountGuardian`; credential guard; `log_on_user`/API-key guards; group and user guards.
2. **US1 Convert** (P1) — `Convert`, admin endpoints and modal, staff log, `sign_in_refused` matrix.
3. **US2 Post as team** (P1) — `PostCreator` attribution, `CreatePost`, controller dispatch, composer picker, per-person limit.
4. **US3 Membership** (P1) — `membership_enforcement` matrix, group setting guard in the UI, ineligible-member reasons.
5. **US4 Edit** (P2) — `PostRevisor` attribution, `RevisePost`, `can_edit_as_team`, history display.
6. **US5 Switch** (P2) — token pointer, `Switch`/`SwitchBack`, banner, FR-039 guards, sessions list, second-factor rule, team app connection, switch log.
7. **US6 Review** (P2) — `ReviewableTeamPost`, `NewPostManager` ordering, queue visibility, review UI, `review_bypass` matrix.
8. **US7 Notifications** (P3) — feed narrowing, endpoints, Team tab, MessageBus ping.
9. **US8 Attribution display and Team page** (P3) — serializers, preload, web hook flag, group Team tab, `attribution_visibility` matrix.
10. **US9 Revert** (P3) — `Revert`, admin UI.
11. **Cross-cutting** — reports, chat guard, feature-off behaviour, developer guide page, `privilege_boundary` matrix, lint and type checks.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
