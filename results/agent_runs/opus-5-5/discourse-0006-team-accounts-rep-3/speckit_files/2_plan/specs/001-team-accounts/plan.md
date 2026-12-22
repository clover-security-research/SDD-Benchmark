# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Turn an existing user into a **team account** that is linked to exactly one group. Group members (**writers**) can post as the account and edit its posts inside chosen team categories. Group owners (**managers**) can also switch their browser or mobile app into the account. A team can hold writers' posts for manager approval. The community sees only the team. Staff and the team see who wrote each post.

Technical approach (details in [research.md](./research.md)):

- **Core feature** behind a new site setting `enable_team_accounts`. Storage:
  - new tables: `team_accounts`, `team_account_categories`, `team_account_posts`, `team_account_post_revisions`;
  - new column `switched_by_user_id` on `user_auth_tokens` and `user_api_keys`.
- **Post and edit as the team** go through the existing `/posts` endpoints with an `as_team_account_id` parameter, decided by a `TeamAccounts::ActAs` policy:
  - Roles are resolved from `group_users` on every request.
  - Destinations are limited to team categories, with no PMs.
  - Staff-gated parameters are vetted with the writer's Guardian.
  - The post is created as the team user through `NewPostManager`/`PostCreator`.
  - Edits use a `RestrictedGuardian` that strips the team user's staff powers. `PostRevisor` gains per-real-editor folding.
- **Direct sign-in is blocked** centrally in `log_on_user`, which anonymous shadows already use, with friendly early refusals on each sign-in route.
- **Switching reuses the anonymous-mode session exchange** (`AnonymousModeSession`, `RetiredUserAuthToken`), so switch-back needs no credentials. Switched tokens and user API keys record the manager. They are revoked when the manager loses ownership: explicitly in `GroupManager`/`GroupOwnerManager`, and by a per-request backstop check.
- **Review before publish** reuses `ReviewableQueuedPost` through a core `NewPostManager` handler, narrowed to team owners and staff, with the writer kept in the payload.
- **Notifications**: the Team tab reads the team account's notifications with a writer filter.
- **Webhooks** include the writer. The staff action log records convert, revert and settings changes.
- **Frontend** uses Glimmer components built from ui-kit primitives and FormKit:
  - composer author picker
  - switch banner
  - user-menu Team tab
  - group Team tab
  - admin convert and revert modals

## Technical Context

**Language/Version**:
- Ruby 3.3+ on Rails 8 (server)
- JavaScript/TypeScript with Ember Octane / Glimmer (`.gjs`/`.gts`) (client)
- SQL migrations via ActiveRecord

**Primary Dependencies**:
- Existing Discourse subsystems:
  - `Service::Base` (service objects)
  - Guardian
  - `PostCreator` / `NewPostManager` / `PostRevisor`
  - `Reviewable`
  - `Auth::DefaultCurrentUserProvider` and `AnonymousModeSession`
  - `GroupManager` / `GroupOwnerManager`
  - `StaffActionLogger` / `GroupActionLogger`
  - MessageBus
  - `Email::Receiver` / `Jobs::UserEmail`
  - `WebHook`
- On the client: FormKit and ui-kit (`DMenu`, `DButton`, `DModal`)
- No new gems or npm packages.

**Storage**: PostgreSQL. 4 new tables and 2 new nullable columns, all additive (see [data-model.md](./data-model.md)). Redis is used only through existing mechanisms (replaced-cookie marks, MessageBus, the editing grace-period cache).

**Testing**:
- RSpec, via `bin/rspec`: model, service, lib/policy, request, serializer, job and system specs with page objects
- QUnit, via `bin/qunit`: component tests
- `bin/lint`

**Target Platform**: Linux server (Discourse web app). Clients are modern desktop and mobile browsers, plus the Discourse mobile app through user API keys.

**Project Type**: Web application, a Rails monolith with an Ember frontend in `frontend/discourse`.

**Performance Goals**:
- Permission checks for acting as the team cost O(1): one indexed `group_users` lookup per team per request, memoized.
- Topic pages add at most 2 queries for attribution (a batched `team_account_posts` lookup and a role lookup per distinct team).
- No N+1 on topic view, the notifications list or the review queue.
- The 140+ member groups in the spec must not regress latency.

**Constraints**:
- Zero-downtime deploys, so only additive pre-deploy migrations.
- No attribution leak on any non-team surface (SC-008).
- Revocation within 1 minute of losing a role (SC-005).
- No writer gains staff powers through a team (SC-007).
- Feature off by default.
- No changes to the JSON:API Kit (owner approval rule in `CLAUDE.md`).

**Scale/Scope**:
- At most 10 team accounts per site by default (setting max 100), and no cap on writers.
- Touches about 25 existing core files and adds about 30 new files (backend and frontend). Covers 8 user stories and 42 functional requirements.

All Technical Context items are resolved. There are no remaining `NEEDS CLARIFICATION` markers (see research R1–R22).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template; no principles have been ratified. Setting up the constitution is a separate step (`/speckit-constitution`) and was not run here, as instructed. In its place, the gates below come from the binding project rules in `CLAUDE.md` and the repository skills.

| # | Gate (source) | Pre-research | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Business logic lives in services, not controllers (`CLAUDE.md` › Services) | PASS | PASS | `TeamAccounts::Convert`, `Revert`, `UpdateSettings` and `Switch` are `Service::Base` classes. Controllers are thin (R14). |
| G2 | Authorization through Guardian and `user.guardian` (`CLAUDE.md` › Security) | PASS | PASS | `TeamAccounts::ActAs` / `SwitchPolicy` are used from Guardian extensions (`lib/guardian/team_account_guardian.rb`). `RestrictedGuardian` is used for edits (R4, R6). |
| G3 | POST/PUT/DELETE for state changes, CSRF, strong params (`CLAUDE.md` › Security) | PASS | PASS | See [contracts/team-accounts-api.md](./contracts/team-accounts-api.md) |
| G4 | Response codes 204/200/201 per rules (`CLAUDE.md` › HTTP) | PASS | PASS | Convert returns 201. Mark-read returns 204. Switch and switch-back return 200 `success_json`, because the client relies on the body as with `toggle_anon`. |
| G5 | Zero-downtime, additive migrations, generators, no app code in migrations (`.skills/discourse-migration`) | PASS | PASS | Additive tables and columns only. No data inserts ([data-model.md](./data-model.md)). |
| G6 | N+1 avoidance, `exists?`, indexed lookups (`CLAUDE.md` › Database) | PASS | PASS | Unique indexes on `(group_id,user_id)` (existing), `team_account_posts.post_id`, and partial indexes on `switched_by_user_id`. Topic-view preloading is batched (R8). |
| G7 | Site settings in `config/site_settings.yml`, `SiteSetting.x` (`CLAUDE.md` › Site settings; `.skills/discourse-site-settings`) | PASS | PASS | `enable_team_accounts`, `max_team_accounts` (R19) |
| G8 | UI built from ui-kit, FormKit for forms, BEM, translatable sentence-case strings (`CLAUDE.md` › JavaScript and UI) | PASS | PASS | See [contracts/ui.md](./contracts/ui.md) |
| G9 | Model types follow the server (`CLAUDE.md` › Comments & Types) | PASS | PASS | The `Post` model (`app/models/post.ts`) gets tracked `team_writer`/`can_edit_as_team`. The admin user (`admin-user.ts`) gets team fields. The TS field interfaces and type tests are updated in the same change. |
| G10 | No JSON:API Kit changes without owner approval (`CLAUDE.md` › JSON:API Kit; `CODEOWNERS`) | PASS | PASS | The Kit is not used and not modified (R20) |
| G11 | Core comments do not name plugins or libraries; describe the mechanism (`CLAUDE.md`) | PASS | PASS | Noted for implementation |
| G12 | XSS / no `innerHTML`, escaped templates (`CLAUDE.md` › Security) | PASS | PASS | All new UI renders through `{{}}` and serialized usernames |
| G13 | Tests via skills (`.skills/discourse-writing-rspec-tests`, `-js-tests`) | PASS | PASS | R22, [quickstart.md](./quickstart.md) |
| G14 | Spec-level security invariants (SC-005, SC-007, SC-008) | PASS | PASS | Explicit negative request and serializer specs are planned for each |

No violations, so Complexity Tracking lists only deliberate design choices that might look like extra complexity.

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── team-accounts-api.md
│   ├── posts-api.md
│   └── ui.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
config/
├── site_settings.yml                         # + enable_team_accounts, max_team_accounts
├── routes.rb                                 # + /team-accounts/*, /admin/team-accounts
└── locales/{server,client}.en.yml            # + team_accounts.* strings

db/migrate/                                   # (generated names)
├── *_create_team_accounts.rb                 # team_accounts + team_account_categories
├── *_create_team_account_posts.rb            # team_account_posts + team_account_post_revisions
└── *_add_switched_by_user_id_to_sessions.rb  # user_auth_tokens + user_api_keys

app/models/
├── team_account.rb                           # NEW
├── team_account_category.rb                  # NEW
├── team_account_post.rb                      # NEW
├── team_account_post_revision.rb             # NEW
├── user.rb                                   # has_one :team_account, #team_account?
├── group.rb                                  # has_one :team_account, destroy guard, admission validation
├── user_auth_token.rb                        # belongs_to :switched_by
├── user_api_key.rb                           # belongs_to :switched_by
├── user_history.rb                           # + team_account_* actions
└── reviewable_queued_post.rb                 # team payload, owner-only visibility, approve/reject rules

app/services/team_accounts/                   # NEW (Service::Base)
├── convert.rb
├── revert.rb
├── update_settings.rb
├── switch.rb                                 # switch + switch_back orchestration
└── revoke_access.rb

lib/team_accounts/                            # NEW policies & helpers
├── role.rb                                   # R3 resolver
├── act_as.rb                                 # R4/R6 predicates, param vetting, writer rate limit
├── switch_policy.rb                          # R10/FR-031
├── restricted_guardian.rb                    # R6
├── review_handler.rb                         # R9 NewPostManager handler
└── notification_scope.rb                     # R15 writer filter

lib/guardian/team_account_guardian.rb         # NEW mixin: can_act_as_team?, can_manage_team?, can_switch_to_team?, can_see_team_writer?
lib/guardian.rb                               # include mixin
lib/guardian/user_guardian.rb                 # can_issue_independent_credentials? excludes team accounts
lib/current_user.rb                           # log_on_user team gate
lib/auth/default_current_user_provider.rb     # team_switch opt, switched_by_user_id, per-request backstop
lib/auth/result.rb                            # team_account refusal
lib/new_post_manager.rb                       # team payload attributes; register handler
lib/post_creator.rb                           # write team_account_posts (opts[:team_writer])
lib/post_revisor.rb                           # team_editor option, per-editor folding, revision rows
lib/group_manager.rb                          # call RevokeAccess on removal
lib/group_owner_manager.rb                    # call RevokeAccess on owner removal
lib/email/receiver.rb                         # TeamAccountLoopError
lib/email/message_builder.rb                  # X-Discourse-Team-Account header
app/models/discourse_connect.rb               # never match team accounts (lookup_or_create_user)

app/controllers/
├── team_accounts_controller.rb               # NEW: show, update, switch, switch_back, notifications, mark_read
├── admin/team_accounts_controller.rb         # NEW: create (convert), destroy (revert)
├── posts_controller.rb                       # as_team_account_id on create/update/show/raw
├── session_controller.rb                     # login_error_check, email_login, forgot_password refusals
├── users/omniauth_callbacks_controller.rb    # refusal
├── user_api_keys_controller.rb               # switched-session key issuance
└── admin/api_controller.rb                   # refuse keys for team accounts

app/serializers/
├── team_account_serializer.rb                # NEW
├── current_user_serializer.rb                # team_accounts, switched_from
├── post_serializer.rb                        # team_writer, can_edit_as_team (+ topic view preload)
├── web_hook_post_serializer.rb               # team_writer
├── reviewable_queued_post_serializer.rb      # team_writer
├── user_auth_token_serializer.rb             # switched_by
└── admin_detailed_user_serializer.rb         # team_account, can_convert..., blockers

app/jobs/regular/user_email.rb                # skip when no group incoming email
app/services/staff_action_logger.rb           # log_team_account_* methods

frontend/discourse/app/
├── components/composer/team-author-picker.gjs        # NEW (U1)
├── components/composer-container.gjs                 # mount picker
├── models/composer.ts                                # as_team_account_id in _create_serializer/_update_serializer
├── models/post.ts                                    # tracked team_writer, can_edit_as_team
├── components/post/team-writer.gjs                   # NEW (U4)
├── components/post.gjs                               # mount team-writer line
├── components/team-account-switch-notice.gjs         # NEW (U7)
├── components/glimmer-site-header.gjs                # mount notice
├── components/user-menu/menu.gjs                     # Team tab(s) (U5)
├── components/user-menu/team-notifications-list.gjs  # NEW
├── components/user-menu/profile-tab-content.gjs      # Switch item (U6)
├── controllers/group.js                              # Team tab (U8)
├── routes/group/team.js, templates/group/team.gjs    # NEW
├── components/group/team-settings-form.gjs           # NEW FormKit form
├── components/groups-form-membership-fields.gjs      # disable public admission (U9)
├── components/reviewable/queued-post.gjs             # writer line (U11)
└── templates/user-activity/pending.gjs               # team label (U12)
frontend/discourse/admin/
├── templates/admin-user/index.gjs                    # convert/revert buttons (U10)
├── components/modal/convert-to-team-account.gjs      # NEW FormKit modal
├── components/modal/revert-team-account.gjs          # NEW FormKit modal
└── models/admin-user.ts                              # convertToTeamAccount, revertTeamAccount, fields

spec/
├── models/team_account_spec.rb
├── services/team_accounts/{convert,revert,update_settings,switch,revoke_access}_spec.rb
├── lib/team_accounts/{role,act_as,switch_policy,restricted_guardian,review_handler}_spec.rb
├── lib/{post_revisor,new_post_manager}_spec.rb          # + team contexts
├── lib/auth/default_current_user_provider_spec.rb        # + switched/backstop contexts
├── lib/email/receiver_spec.rb                            # + loop guard
├── requests/{team_accounts_controller,admin/team_accounts_controller}_spec.rb
├── requests/{posts_controller,session_controller,user_api_keys_controller}_spec.rb  # + team contexts
├── serializers/{post,current_user,web_hook_post}_serializer_spec.rb                 # + leak sweep
├── fabricators/team_account_fabricator.rb
└── system/team_accounts_spec.rb (+ page_objects/components/team_author_picker.rb, …)
frontend/discourse/tests/integration/components/{team-author-picker,team-account-switch-notice}-test.gjs
```

**Structure Decision**: This uses the existing Discourse monolith layout. The server lives in `app/` and `lib/` (with `config/` and `db/migrate/`), and the Ember client in `frontend/discourse/app` and `frontend/discourse/admin`. New code is grouped under the `TeamAccounts` namespace:
- `app/services/team_accounts/` for services;
- `lib/team_accounts/` for policies and helpers;
- `app/models/team_account*.rb` for models.

Integration points are small, targeted edits to existing files, listed above. No new top-level directories, plugins or packages are introduced.

## Implementation phasing (input for `/speckit-tasks`)

1. **Foundation**: site settings, migrations, models, `Role`, fabricators, and the Guardian mixin skeleton.
2. **US2 Convert/revert + FR-006 sign-in block** (P1): services, admin controller, sign-in gates, admin UI.
3. **US3 Membership** (P1): group validations and destroy guard, `RevokeAccess` hooks, membership UI tweaks.
4. **US1 Post as team** (P1): `ActAs`, `PostsController#create`, `team_account_posts`, writer rate limit, composer picker, attribution line, serializer leak tests.
5. **US4 Edit as team** (P2): `RestrictedGuardian`, `PostRevisor` changes, raw-loading gates, Edit button.
6. **US5 Review before publish** (P2): handler, reviewable changes, pending posts.
7. **US6 Switching** (P2): provider and exchange changes, backstop, user API keys, banner, session list.
8. **US7 Notifications** (P3): endpoints, MessageBus, user-menu tab, email routing, loop guard.
9. **US8 Team tab and webhooks** (P3): group Team tab, settings form, webhook serializer.
10. **Polish**: lint, system specs, quickstart run-through.

## Complexity Tracking

There are no constitution or `CLAUDE.md` violations. The following design choices add moving parts on purpose and are recorded for reviewers:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| `RestrictedGuardian` for edits as the team | Moderator team accounts must not give writers staff edit powers (FR-018, SC-007) | Using `Guardian.new(team_user)` directly would bypass edit time limits and allow editing others' posts |
| Per-request backstop check on switched tokens and keys | SC-005, plus bulk `update_all`/`delete_all` membership paths that skip callbacks | Relying only on event hooks leaves gaps whenever a new membership code path is added |
| Separate `team_account_post_revisions` table | Per-editor folding and private attribution (FR-023, FR-038) | Storing the editor in `post_revisions.modifications` would expose it to everyone who can see revisions |
| Generalizing the anonymous-mode exchange for switching | Credential-free switch-back with login-id continuity (FR-028) | A new parallel session mechanism would duplicate hardened token-retirement logic |
