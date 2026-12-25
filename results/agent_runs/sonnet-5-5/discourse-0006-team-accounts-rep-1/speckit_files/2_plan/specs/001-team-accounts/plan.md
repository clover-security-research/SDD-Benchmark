# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

## Summary

Let an admin convert an official account (e.g. `@Support`) into a *team account*: a passwordless user bound to one existing group (members = writers, owners = managers) and a set of team categories. Writers post/edit as the team through an `as_team_account` request parameter evaluated by a new Guardian mixin; managers can switch into the account (a session of the team user tagged with the manager). Optional "Review before publish" reuses `ReviewableQueuedPost`. Core Rails + Ember feature, built from services, Guardian helpers, a few new tables and existing UI surfaces (composer, post menu, user menu, group page). Authorization is re-derived from live group membership on every request (FR-011); nothing is cached in sessions.

## Technical Context

**Language/Version**: Ruby on Rails (repo's current Ruby/Rails), Ember.js Glimmer components (`.gjs`), TypeScript for platform-level code, SCSS (BEM)

**Primary Dependencies**: Existing Guardian, `Service::Base`, `Reviewable`/`ReviewableQueuedPost`, `PostCreator`/`PostRevisor`, `UserAuthToken`, `DefaultCurrentUserProvider`, `StaffActionLogger`, `Notification`, FormKit, ui-kit `d-*` components. No new gems/npm packages.

**Storage**: PostgreSQL via new migrations: `team_accounts`, `team_account_categories`, `team_post_authors`, nullable `user_auth_tokens.switched_by_user_id`. Plus site settings. Migrations follow `.skills/discourse-migration`.

**Testing**: RSpec (model, service, guardian, request, system with page objects) and QUnit (composer author picker, banner, Team tab, user menu). Skills: `discourse-writing-rspec-tests`, `discourse-writing-js-tests`.

**Target Platform**: Discourse web (Linux server) + DiscourseHub mobile app via existing user API key / push subscription flow.

**Project Type**: Web application (Rails backend + Ember frontend in one repo; core, not a plugin — it touches login, Guardian, composer and groups).

**Performance Goals**: Per-request ownership checks must be one indexed lookup (`team_accounts.user_id`, `group_users`); no N+1 on post serialization of "written by" (preload `team_post_authors`, only for managers/staff).

**Constraints**: Gated by site setting `team_accounts_enabled`; no capability granted beyond posting/editing (FR-016); manager/writer rights never cached beyond the request; JSON:API Kit is not used or modified (see Constitution Check).

**Scale/Scope**: ≤10 team accounts per site by default (`max_team_accounts`); writers per team in the tens to hundreds.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so it imposes no gates. The binding rules in this repo are those in `CLAUDE.md`; they are used as the gates:

| Gate (CLAUDE.md) | Status |
|---|---|
| JSON:API Kit change requires owner approval (`CODEOWNERS`, `@Flink`) | PASS — plan uses existing classic controllers (posts, users, groups, notifications) and adds none under `lib/json_api_kit`, `app/controllers/json_api_kit`, `config/api_changes`. If a Kit gap is found later, stop and ask the engineer to contact `@discourse/dev-xp`. |
| Business logic in `Service::Base` services, not controllers | PASS — convert, revert, settings, switch, switch back are services. |
| Authorization through Guardian (`user.guardian`) | PASS — new `TeamAccountGuardian` mixin. |
| Use ui-kit/FormKit/BEM; translatable sentence-case strings | PASS — planned in frontend structure. |
| Site settings per `discourse-site-settings` skill; migrations per `discourse-migration` | PASS — planned. |
| Update model `Fields` types when serializer changes | PASS — `Post`, `Group`, `User`/`CurrentUser` serializers changes listed; tasks must update types. |
| Core docs/comments never name plugins | PASS. |

Post-design re-check: PASS (no violations; Complexity Tracking empty). Residual risk recorded in research.md R6/R7.

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── team-accounts-api.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
app/models/
├── team_account.rb                  # belongs_to user, group, converted_by; has_many categories
├── team_account_category.rb
├── team_post_author.rb              # post -> writer
└── user_auth_token.rb               # + switched_by_user association
app/services/team_account/
├── convert.rb  revert.rb  update_settings.rb  switch.rb  switch_back.rb
lib/guardian/team_account_guardian.rb  # included in lib/guardian.rb; also hooks in post_guardian.rb
lib/team_account/                       # resolver for as_team_account param, writer recording
app/controllers/
├── admin/team_accounts_controller.rb   # convert / revert (admin only)
├── team_accounts_controller.rb         # settings, switch, switch_back, notifications
├── posts_controller.rb / topics_controller.rb   # accept as_team_account; show/raw
├── session_controller.rb, users_controller.rb, omniauth/DiscourseConnect paths  # refuse team sign-in
app/serializers/                        # post (written_by), group (team), current_user (team_accounts), user_auth_token
lib/auth/default_current_user_provider.rb  # switched session + per-request ownership re-check
app/models/reviewable_queued_post.rb    # team payload + visibility
app/jobs/regular/ (notification email routing via group incoming email)
config/routes.rb  config/site_settings.yml  config/locales/{server,client}.en.yml
db/migrate/2026122*_create_team_accounts.rb (+ add switched_by_user_id)
frontend/discourse/app/
├── components/composer-author-picker.gjs, team-switch-banner.gjs, group-team-tab (route+components)
├── components/user-menu/team-notifications-list.js, user-menu tab registration
├── models/composer.js (as_team_account on save), services/composer.js
├── post menu edit button + raw load via as_team_account
├── data/ (WarpDrive/Fields types updated)
frontend/discourse/admin/ (convert/revert screen, group-warning)
frontend/discourse/app/ (stylesheets in app/assets/stylesheets/common/ using BEM)
spec/{models,services,lib/guardian,requests,system}/… and frontend/discourse/tests/
```

**Structure Decision**: Single Discourse core repo; backend logic in services + a Guardian mixin, new data in three small tables, UI in existing composer/post-menu/user-menu/group-page surfaces. Not a plugin because it changes sign-in, sessions, Guardian and core UI.

## Complexity Tracking

No constitution violations to justify.
