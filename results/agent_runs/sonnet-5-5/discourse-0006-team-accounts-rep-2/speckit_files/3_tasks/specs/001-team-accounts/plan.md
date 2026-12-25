# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

## Summary

Convert an existing user into a *team account* backed by a non-automatic group (members = writers, owners = managers). Core (not a plugin) because it touches authentication, Guardian, PostCreator/PostRevisor, reviewables, notifications and the composer.

Technical approach (details in [research.md](./research.md)):

- **Data**: new `team_accounts` table (1:1 user, 1:1 group, category list, `review_before_publish`, converter) plus a `team_post_attributions` table (post / revision → real writer/editor) and a nullable `team_user_id` on `user_auth_tokens` (switched session). Writer identity is **never** put in `posts.custom_fields`, so default serializers cannot leak it.
- **Conversion/revert**: `TeamAccount::Convert` / `TeamAccount::Revert` services (`Service::Base`) that strip credentials, revoke tokens and API keys, set the email, turn off free join (`groups.public_admission`), and write `StaffActionLogger` entries.
- **Credential lockout**: a single `User#team_account?` predicate checked in every sign-in path (session, email login, omniauth, SSO/DiscourseConnect, password reset, user API key authorization, 2FA enrolment).
- **Acting as the team**: a request param `as_team_user_id` is resolved by one `TeamAccount::Actor` object, which re-checks live group membership, enabled setting, category scope and personal-message exclusion on every request, then runs the existing `PostCreator`/`PostRevisor` as the team user. Guardian gains narrow `can_act_as_team?`, `can_edit_team_post?`, `can_manage_team?`, `can_switch_to_team?`, `can_see_team_writer?` methods; the team user's own guardian is used for permission, rate limit and slow-mode checks.
- **Review**: a new `ReviewableTeamPost` (subclass of `Reviewable`, modelled on `ReviewableQueuedPost`) holding new posts and edit payloads; only managers/staff can see/decide (`Reviewable.viewable_by`), approval runs creator/revisor as the team at approval time.
- **Switching**: extends the existing auth-token mechanism (like impersonation) via `UserAuthToken#team_user_id`, without the impersonation expiry; resolved per request in `Auth::DefaultCurrentUserProvider` with a live manager check; mobile uses the existing User API key flow, with keys tagged `switched_by_user_id` and revoked on role loss.
- **Notifications**: `GET /team-accounts/:id/notifications` reusing `NotificationsController` query logic, with PM-notification filtering for non-managers; badge merged in the user-menu.
- **Frontend**: composer author picker (Glimmer, ui-kit `d-*` primitives, FormKit for the Team tab setting form and conversion modal), switched-session banner, Team tab on the group page, notification-menu tab, admin conversion UI.
- **Delivery**: gated behind a new `team_accounts_enabled` site setting (default false) and `max_team_accounts` (default 10); rollout via the existing upcoming-changes mechanism is deferred to GA.

## Technical Context

**Language/Version**: Ruby 3.3 / Rails (repo `Gemfile`); JavaScript + Glimmer `.gjs` / TypeScript for platform code (Ember, repo `package.json`)

**Primary Dependencies**: Rails, ActiveRecord, Discourse `Service::Base`, Guardian, `Reviewable`, `PostCreator`, `PostRevisor`, `StaffActionLogger`, `Auth::DefaultCurrentUserProvider`, FormKit, ui-kit (`d-*`), MessageBus. No new gems or npm packages.

**Storage**: PostgreSQL; 2 new tables, 2 new columns (`user_auth_tokens.team_user_id`, `user_api_keys.switched_by_user_id`), 3 new site settings, 1 new reviewable type (STI on existing `reviewables`).

**Testing**: RSpec (`bin/rspec`: model, service, request, guardian, job, system specs with fabricators and page objects) and QUnit (`bin/qunit`: component/acceptance tests), following the `discourse-writing-rspec-tests` and `discourse-writing-js-tests` skills.

**Target Platform**: Linux server (Rails) + browser (Ember SPA) + the official mobile app via existing User API key flow.

**Project Type**: Web application (monolith: `app/`, `lib/`, `frontend/discourse/`), core feature.

**Performance Goals**: Team capability checks add at most two indexed lookups per request on requests that carry `as_team_user_id` or a switched token; no added queries for requests without them (setting off or no team accounts: single cached boolean). Team notification tab and Team tab pages paginate (default page 30). Team group of 140+ members behaves as today.

**Constraints**: Roles evaluated live on every request (FR-018) — no caching of role across requests beyond the request; writer identity never serialized outside `can_see_team_writer?`; no changes to the JSON:API Kit; no admin impersonation or anonymous-mode behaviour change.

**Scale/Scope**: ≤ `max_team_accounts` (default 10) teams per site; groups up to ~140 members; ~54 functional requirements across 8 user stories.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles). Per the decision recorded in [research.md](./research.md) R-01, the repository's `CLAUDE.md` rules and the Discourse developer guides are treated as the governing constitution.

| Gate (source) | Status | Notes |
|---|---|---|
| Business logic in services, not controllers (CLAUDE.md "Services") | PASS | Convert, Revert, Review-setting update, Switch, Act-as are services |
| Guardian for authorization, `user.guardian` shorthand | PASS | New Guardian module `TeamGuardian` |
| JSON:API Kit change requires owner approval (CLAUDE.md, CODEOWNERS `@Flink`) | PASS | Plan uses classic controllers/serializers; **no file under the Kit paths is changed**. Nothing in the spec needs a Kit capability. If one is found later, stop and ask the engineer to contact `@discourse/dev-xp` |
| Migrations skill | PASS | Migrations written under `discourse-migration` skill: additive, tables created with indexes, no backfill |
| Site setting conventions | PASS | `discourse-site-settings` skill: `team_accounts_enabled`, `max_team_accounts`, writer-in-webhook opt-in is a per-webhook flag, not a setting |
| Frontend: ui-kit, FormKit, BEM, translatable sentence-case strings, no empty backing classes | PASS | See structure |
| Security: no `innerHTML`, strong params, POST/PUT/DELETE for state changes, 204/200/201 rules | PASS | See contracts |
| No plugin/library names in core comments | PASS | |
| Tests alongside implementation | PASS | Listed in structure |
| Type updates when serializers change (`Fields` interface + type test) | PASS | `User`, `Post`, `Group` models updated in same change |

**Post-design re-check**: PASS (no violations; Complexity Tracking empty).

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── http-api.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
db/migrate/
├── 2026122301xxxx_create_team_accounts.rb
├── 2026122302xxxx_create_team_post_attributions.rb
└── 2026122303xxxx_add_team_columns_to_tokens_and_api_keys.rb

app/models/
├── team_account.rb
├── team_post_attribution.rb
├── reviewable_team_post.rb
└── (edits) user.rb, group.rb, user_auth_token.rb, user_api_key.rb, post_revision.rb

app/services/team_account/
├── convert.rb  revert.rb  update_settings.rb  switch.rb  switch_back.rb
└── actor.rb                       # resolves & validates as_team_user_id per request

lib/guardian/team_guardian.rb      # included by Guardian
lib/team_accounts/                 # credential lockout helpers, writer visibility, session reaper
app/controllers/
├── team_accounts_controller.rb    # show / settings / posts / notifications / switch
├── admin/team_accounts_controller.rb  # convert / revert / preview
└── (edits) posts_controller, topics_controller, notifications_controller,
    session_controller, users_controller, user_api_keys_controller,
    groups_controller, admin/users_controller
app/serializers/
├── team_account_serializer.rb  team_post_attribution_serializer.rb
└── (edits) post, basic_group, current_user, post_revision serializers
app/jobs/regular/end_team_switched_sessions.rb
lib/auth/default_current_user_provider.rb  (edit)
lib/post_creator.rb, lib/post_revisor.rb   (edit: record attribution, review hook)
lib/staff_action_logger.rb                 (edit: team_account_* actions)
config/site_settings.yml, config/locales/{server,client}.en.yml, config/routes.rb

frontend/discourse/app/
├── components/composer-team-author-picker.gjs
├── components/team-switch-banner.gjs
├── components/group-team-tab.gjs          (+ route/template under routes/group-team)
├── components/user-menu/team-notifications-list.gjs
├── components/modal/convert-team-account.gjs
├── models/ (WarpDrive/RestModel per `discourse-warpdrive-models` skill) team-account
└── (edits) composer model, user-menu, current-user, post-menu "written by" line,
    admin user page, styles in frontend/discourse/app/stylesheets/ (BEM)

spec/ {models,services/team_account,requests,lib/guardian,jobs,system}/…  and
frontend/discourse/tests/{unit,integration,acceptance}/… for the new components
```

**Structure Decision**: Single Rails monolith with the Ember frontend, in core, using the existing directory conventions; behaviour lives in `TeamAccount::*` services and one Guardian module, controllers stay thin.

## Complexity Tracking

No constitution violations to justify.
