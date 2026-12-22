# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A site admin converts an existing account into a **team account** linked to one **team group** and one or more **team categories**. Group members are **writers**, who post and edit as the team in team categories from their own logins. Group owners are **managers**, who can also switch their session into the account, review writers' work and manage the team. Readers see only the team account; the team and staff see who wrote each post.

The technical approach is entirely in Discourse core, behind `enable_team_accounts`:

- **Identity and sign-in**:
  - Conversion strips every credential under the existing credential lock.
  - `log_on_user` (the single sign-in choke point) refuses team accounts.
  - The provider accepts a team-account token or app key only if it was created by a still-valid manager **switch**.
  - Switching reuses the anonymous-mode session exchange (`AnonymousModeSession.exchange!`) and records each credential in `team_account_switches`.
- **Posting as the team**: a `Guardian::TeamActing` guardian gives the team account's posting rights but caps every privilege predicate at the writer's. Pre-checks run first with the writer's own guardian: visible topic, team category, no PMs, team-authored non-deleted non-whisper posts. `PostCreator` and `PostRevisor` already accept an injected guardian. They gain `team_writer` options that write `team_post_authors` and `team_post_revision_authors` and stop grace-period folding across writers.
- **Review before publish**:
  - New posts use a `NewPostManager` handler that queues `ReviewableQueuedPost` items.
  - Edits use a new `ReviewableTeamPostEdit` with version-conflict detection.
  - `Reviewable.viewable_by` is scoped through `team_account_reviewables` so managers see only their team's items.
- **Notifications**: a Team tab per team in the user menu, backed by `Notification::Feed.new(team_user, viewer: writer.guardian)` with a writer allow-list. Mark-read writes to the team account's notifications. MessageBus pings carry no content.
- **Attribution**: guardian-gated `team_writer` serializer attributes, the group-page Team tab, and the staff action log.

## Technical Context

**Language/Version**: Ruby ~> 4.0 / Rails (backend), JavaScript and Glimmer (`.gjs`) on Ember ~7.3 for business-logic UI. TypeScript only where the composer model (`composer.ts`) is touched.

**Primary Dependencies**: Existing Discourse subsystems only:
- `Guardian`, `PostCreator`, `NewPostManager`, `PostRevisor`, `Reviewable`
- `Notification::Feed`, `DefaultCurrentUserProvider`, `AnonymousModeSession`, `UserApiKey`
- `StaffActionLogger`, `Service::Base`, MessageBus, `DistributedCache`
- FormKit and ui-kit (`d-*`) on the frontend

No new gems or npm packages.

**Storage**: PostgreSQL. There are 7 new tables:
- `team_accounts`
- `team_account_categories`
- `team_post_authors`
- `team_post_revision_authors`
- `team_account_reviewables`
- `team_account_switches`
- a new `ReviewableTeamPostEdit` STI type in `reviewables`

There are no changes to existing columns. Redis holds the existing replaced-cookie marks and the registry cache.

**Testing**: RSpec (`bin/rspec`) covers models, services, request, serializer and system specs, following `.skills/discourse-writing-rspec-tests`. QUnit (`bin/qunit`) covers components and acceptance, following `.skills/discourse-writing-js-tests`. `bin/lint --fix` runs on changed files.

**Target Platform**: Discourse web app (desktop and mobile web) on Linux servers. The mobile app integrates only through the existing user API key authorization flow.

**Project Type**: Web application, a Rails monolith with an Ember frontend in the same repository.

**Performance Goals**:
- Zero extra queries per request for users with no team role. The team user ids come from an in-memory `DistributedCache`, at most `max_team_accounts`.
- At most one extra indexed query per request for team members, memoised on the guardian (role lookup).
- Topic view `team_writer` preload is a single query per page.
- SC-007: a manager's role loss revokes switch credentials within 1 minute. It is eager via hooks, and also checked on every request.

**Constraints**:
- Zero-downtime migrations (pre-deploy only, additive).
- The writer is never exposed to non-team, non-staff viewers (SC-006).
- No grace-period path publishes an unreviewed writer change (SC-005).
- The JSON:API Kit must not be modified (CODEOWNERS); it is not used.
- All strings are translatable and in sentence case.

**Scale/Scope**: ≤ 10 team accounts per site by default, ≤ 100 at the cap. Teams up to ~140 members without per-writer config. Roughly 7 migrations, ~25 new backend files and ~15 frontend files, plus hooks in ~20 existing files.

All Technical Context unknowns are resolved in [research.md](./research.md) (R1–R20). No `NEEDS CLARIFICATION` remains.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the **unfilled template**: its principles are placeholders. Per research R20, the gates below are taken from the project's binding guidance in `CLAUDE.md` and the `.skills/` conventions. Running `/speckit-constitution` is recommended to make these explicit.

| # | Gate (source) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Business logic in `Service::Base` services, not controllers (CLAUDE.md "Services") | PASS: planned | PASS: `TeamAccounts::Convert`, `Revert`, `Update`, `Switch`, `SwitchBack`, `MarkNotificationsRead` are services. Controllers stay thin |
| G2 | Authorization via Guardian, `user.guardian` shorthand, POST/PUT/DELETE for state changes (Security) | PASS | PASS: `can_switch_to_team_account?`, `can_see_team_attribution?`, `can_manage_team_account?`, `Guardian::TeamActing`. No state change on GET |
| G3 | No privilege escalation, input validated server-side (Security) | PASS | PASS: privileges capped at the writer (R2), FR-011 checks per request, the switch is revalidated per request (R8), credential-change gates while switched (R10) |
| G4 | XSS safety: escaped output, no `innerHTML` | PASS | PASS: usernames rendered via `{{}}` and the diff via the existing sanitized reviewable diff helpers |
| G5 | Migrations follow the `discourse-migration` skill: generators, additive pre-deploy, no app code in migrations | PASS | PASS: new tables only, FK `ON DELETE` declared, indexes listed in data-model.md |
| G6 | DB performance: no N+1, `exists?`, indexes (Database & Performance) | PASS | PASS: TopicView preload, registry cache, indexed join tables |
| G7 | UI uses ui-kit primitives, FormKit for forms, BEM CSS, no empty backing classes | PASS | PASS: see contracts/ui.md |
| G8 | Translatable sentence-case strings with placeholders | PASS | PASS |
| G9 | HTTP codes: 204 for no-body actions, 201 for creates, 200 when returning data | PASS | PASS: convert → 201, mark-read → 204, revert/switch → 200 with data used by the client |
| G10 | JSON:API Kit is changed only with owner approval | PASS: not used (R18) | PASS |
| G11 | Model types follow the server: when serializer output changes, update the model's `Fields` interface and type test | PASS | PASS: the only typed model touched is `composer.ts` (`teamAccountId`). `currentUser`, `post` and reviewable models are untyped JS today. If a typed `Fields` interface exists at implementation time, update it in the same change |
| G12 | Tests per skill. `bin/lint --fix` before handoff | PASS | PASS: quickstart.md lists the suites |
| G13 | Core comments never name plugin features or libraries | PASS | PASS |
| G14 | Knowledge persisted for all developers | PASS | PASS: plan, research and contracts in `specs/`. A developer guide page is proposed as a task |

**Result**: all gates pass, with no violations to justify. Complexity Tracking lists the deliberate complexity choices for review.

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
│   └── ui.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
db/migrate/
└── <generated>_create_team_accounts_tables.rb          # one migration per table group (bin/rails g migration)

app/models/
├── team_account.rb                     # NEW
├── team_account_category.rb            # NEW
├── team_post_author.rb                 # NEW
├── team_post_revision_author.rb        # NEW
├── team_account_reviewable.rb          # NEW
├── team_account_switch.rb              # NEW
├── reviewable_team_post_edit.rb        # NEW (Reviewable STI)
├── user.rb                             # team_account?, has_one :team_account
├── group.rb                            # admission validation, destroy guard
├── reviewable.rb                       # viewable_by: managed team scope
├── reviewable_queued_post.rb           # team-aware actions, re-check on approve, writer notified on reject
└── user_history.rb                     # new staff actions

app/services/team_accounts/
├── convert.rb                          # NEW Service::Base (FR-001–006, 008)
├── revert.rb                           # NEW (FR-007, 008)
├── update.rb                           # NEW categories/review toggle (FR-019, 008)
├── switch.rb / switch_back.rb          # NEW (FR-022, 023)
├── mark_notifications_read.rb          # NEW (FR-024)
└── revoke_switches.rb                  # NEW (FR-023, SC-007)
app/services/staff_action_logger.rb     # log_team_account_* methods

app/controllers/
├── team_accounts_controller.rb         # NEW show/update/switch/switch_back/notifications/mark_read/counts
├── admin/team_accounts_controller.rb   # NEW convert/revert
├── posts_controller.rb                 # team_account_id on create/update/show/raw
├── user_api_keys_controller.rb         # record switch on key creation
├── users_controller.rb                 # second_factor_management_access, rename_passkey deny when switched
├── session_controller.rb               # polite refusal in forgot_password / email login
└── reviewables_controller.rb           # (no route change; guardian-driven)

app/serializers/
├── team_account_serializer.rb          # NEW (Team tab)
├── team_account_admin_serializer.rb    # NEW
├── reviewable_team_post_edit_serializer.rb  # NEW
├── post_serializer.rb                  # team_writer, can_edit_as_team
├── post_revision_serializer.rb         # team_writer
├── current_user_serializer.rb          # team_accounts, team_account_switch
├── user_auth_token_serializer.rb       # switched_by
├── admin_detailed_user_serializer.rb   # team_account, can_convert_to_team_account
└── group_show_serializer.rb            # team_account_id

lib/team_accounts.rb                    # NEW enabled?, wiring (events, NewPostManager handler)
lib/team_accounts/
├── roles.rb                            # NEW role resolution (FR-009, 011)
├── registry.rb                         # NEW DistributedCache of team user ids
├── acting_context.rb                   # NEW pre-checks for create/edit/load (FR-014–016)
└── new_post_handler.rb                 # NEW review queue handler (FR-020)
lib/guardian/team_acting.rb             # NEW capped guardian (FR-015)
lib/guardian/team_account_guardian.rb   # NEW mixin: can_switch…, can_see_team_attribution?, can_manage_team_account?
lib/guardian/user_guardian.rb           # credential gates while switched; can_see_review_queue?
lib/current_user.rb                     # log_on_user team-account guard
lib/auth/default_current_user_provider.rb  # guard + switch exchange + per-request switch validation
lib/post_creator.rb                     # team_writer_id → TeamPostAuthor
lib/post_revisor.rb                     # team_writer → TeamPostRevisionAuthor, no cross-writer folding
lib/group_owner_manager.rb              # revoke on owner removal
lib/group_destroyer.rb                  # refuse while linked
lib/topic_view.rb (via on_preload)      # team_writer preload
app/jobs/regular/team_accounts/revoke_all_switches.rb  # NEW (feature disabled)
app/services/user/create_password_reset_token.rb, app/services/email_login_code/request.rb  # skip team accounts

config/routes.rb                        # team-accounts + admin routes
config/site_settings.yml                # enable_team_accounts, max_team_accounts
config/locales/server.en.yml, client.en.yml

frontend/discourse/app/
├── components/composer/team-author-picker.gjs        # NEW
├── components/post/team-writer.gjs                   # NEW
├── components/team-account-switch-notice.gjs         # NEW banner
├── components/user-menu/team-notifications-list.js   # NEW
├── components/reviewable-team-post-edit.gjs          # NEW
├── components/team-account/team-tab.gjs (+ form)     # NEW
├── lib/user-menu/team-tab.js                         # NEW UserMenuTab subclass
├── routes/group-team.js, templates/group/team.gjs    # NEW
├── controllers/group.js                              # team tab
├── components/user-menu/menu.gjs, profile-tab-content.gjs  # team tabs, Switch item
├── components/glimmer-site-header.gjs                # banner mount
├── components/post/menu/buttons/edit.gjs             # can_edit_as_team
├── models/composer.ts                                # teamAccountId serialize/draft
├── instance-initializers/subscribe-user-notifications.js  # team ping
└── templates/preferences/security.gjs                # switched_by
frontend/discourse/admin/
├── templates/admin-user/index.gjs, controllers/admin-user/index.js  # convert/revert entry points
└── components/modal/convert-to-team-account.gjs, revert-team-account.gjs  # NEW

spec/
├── models/team_account_spec.rb, reviewable_team_post_edit_spec.rb, …
├── services/team_accounts/*_spec.rb
├── lib/team_accounts/*_spec.rb, lib/guardian/team_acting_spec.rb
├── requests/team_accounts_controller_spec.rb, requests/admin/team_accounts_controller_spec.rb
├── serializers/*team*_spec.rb
├── fabricators/team_account_fabricator.rb
└── system/team_accounts/*_spec.rb (+ page objects in spec/system/page_objects)
frontend/discourse/tests/
├── integration/components/team-author-picker-test.gjs, team-writer-test.gjs, …
└── acceptance/team-accounts-test.js
```

**Structure Decision**: This is a single Rails and Ember monolith, so the existing core layout is used as is. Backend domain logic lives in a `TeamAccounts` namespace (`app/services/team_accounts/`, `lib/team_accounts/`). The models are flat in `app/models/`, per Discourse convention. Frontend UI goes into the existing component, route and admin directories. A plugin was rejected (research R1) because the feature has to change sign-in, session-exchange and reviewable-visibility code that has no plugin hooks.

## Implementation phasing (input to `/speckit-tasks`)

1. **Foundation**: site settings, migrations and models, `Registry`, `Roles`, `TeamActing` guardian, fabricators.
2. **US2** (P1): convert and revert services and admin endpoints and UI; sign-in refusal at the choke point and entry points; staff action log.
3. **US1 + US3** (P1): post-as and edit-as through `PostsController`, `ActingContext`, `PostCreator` and `PostRevisor` authorship; composer picker; edit button.
4. **US4** (P2): new-post handler, `ReviewableTeamPostEdit`, reviewable scoping, Team tab settings form.
5. **US5** (P2): switch and switch back, per-request validation, revocation hooks, app-key recording, banner, credential gates.
6. **US6** (P2): team notifications endpoints, writer allow-list, MessageBus ping, user-menu tab.
7. **US7** (P3): attribution serialization and UI, group Team tab, privacy matrix specs.
8. **Polish**: feature-disable job, developer guide page, `bin/lint --fix`.

## Risks and open items for sign-off

- **Spec decisions 1–9** still need product and engineering sign-off (spec.md). The design follows the spec as written.
- **Reuse of `AnonymousModeSession`** for manager switches mixes two concepts in one table. If reviewers prefer, a dedicated `team_account_sessions` exchange table can mirror it. This affects R8 only.
- **Admin "All users" API keys** can still act as a team account via `Api-Username` (R9). This is accepted because such keys are already admin-level.
- **Rate limits** are shared by all writers through the team account (FR-010 edge case, accepted).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

There are no constitution violations. The deliberate complexity below is recorded for reviewers:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| `Guardian::TeamActing` capped guardian | FR-015: posting rights of the team without its moderation powers | Plain team guardian leaks staff powers. Ad-hoc opt stripping is brittle |
| New `ReviewableTeamPostEdit` type | FR-020: edits must be held before publish | `review_every_post` is post-hoc, so the edit is already live |
| `team_account_switches` + per-request validation | FR-023 / SC-007: revoke on role loss even via `update_all` membership paths | Eager hooks alone miss `GroupOwnerManager.remove` and future paths |
| Separate authorship tables | FR-027 privacy, Team tab queries | Custom fields leak through allow-lists and aren't indexed for "recent team posts" |
