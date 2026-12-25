# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` (no git branch exists; detached HEAD) | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

## Summary

An admin converts a normal account into a *team account*, backed by one existing group (members = writers, owners = managers) and a set of team categories. Writers post and edit as the team from their own login. Managers switch into the team account through a session exchange. Review-before-publish holds writer posts and edits in a new reviewable type. Notifications and attribution are exposed through a Team tab and a managers-only "written by" display.

The implementation lives in **core Discourse**, because it touches auth, Guardian, PostCreator, PostRevisor, the review queue, notifications and the group page. It follows existing precedents rather than new frameworks:

- Session switching reuses the `AnonymousModeSession` token-exchange pattern (`app/models/anonymous_mode_session.rb`, `lib/auth/default_current_user_provider.rb`).
- Held posts and edits use the `Reviewable` STI (`ReviewableQueuedPost` precedent).
- Business logic goes in `Service::Base` services under `app/services/team_account/`, and permissions go in Guardian.
- Everything is gated by the `team_accounts_enabled` site setting (FR-006); no upcoming-change flag is used.

Decisions D1–D7 from the spec are adopted unchanged (see [research.md](./research.md)).

## Technical Context

**Language/Version**: Ruby (Rails, version per `Gemfile.lock`) for the backend; JavaScript/Glimmer (`.gjs`) for the frontend; TypeScript only for new platform-level code.

**Primary Dependencies**: Existing only: ActiveRecord, `Service::Base`, Guardian, `PostCreator`/`PostRevisor`/`NewPostManager`, `Reviewable`, `Notification`, `StaffActionLogger`, `UserAuthToken`, `UserApiKey`, FormKit and ui-kit `d-*` components. No new gems or npm packages.

**Storage**: PostgreSQL. New tables `team_accounts`, `team_account_categories`, `team_post_authors` and `team_account_sessions`, plus a new `ReviewableTeamPost` STI type on the existing `reviewables` table (payload in its JSON column). `posts` and `post_revisions` are unchanged: the real editor is recorded in `team_post_authors` (see [data-model.md](./data-model.md)). Migrations follow `.skills/discourse-migration`.

**Testing**: RSpec (`bin/rspec`) for models, services, guardian, requests and system specs, with fabricators and page objects. QUnit (`bin/qunit`) for the composer author picker, user menu, banner and group Team tab. Lint with `bin/lint --fix <files>`.

**Target Platform**: Linux server (Discourse web + Sidekiq); browser frontend; mobile app via the existing User API Key flow.

**Project Type**: Web application (Rails backend + Ember frontend in a single repository).

**Performance Goals**: Group-membership role derivation (FR-010) is a cached-per-request single query (`group_users` for one group). Notifications Team tab uses an indexed query on `notifications.user_id`. No extra queries on non-team pages beyond one memoized `TeamAccount` lookup per Guardian.

**Constraints**: Role changes take effect on the next request (FR-012). Switched sessions end within 1 minute of removal (SC-005); the plan ends them synchronously on the group-membership change hook, with a Sidekiq sweep as a backstop. Switched sessions use normal session lifetime (SC-008). A team account must be unreachable by every credential type (FR-004).

**Scale/Scope**: At most 10 team accounts per site by default (setting). Teams of 140 or more members are supported with no per-team cap.

**Open Questions Resolved**: none remain (see [research.md](./research.md)).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template** (all placeholders), so it defines no enforceable principles. The effective gates are therefore the repository's `CLAUDE.md` rules, evaluated here:

| Gate (source) | Status |
|---|---|
| JSON:API Kit must not be changed without owner approval (CLAUDE.md, CODEOWNERS `@Flink`) | PASS. No Kit files are touched. Endpoints are classic controllers (see [contracts/](./contracts/)). `UserResource`/`GroupResource` are not modified. |
| Business logic in `Service::Base` services | PASS. Conversion, revert, switch, review actions are services. |
| Authorization via Guardian | PASS. New `TeamAccountGuardian` module. |
| Frontend: ui-kit, FormKit, BEM, translatable sentence-case strings | PASS (planned). |
| Migrations skill | PASS. Required at implementation. |
| Site settings skill | PASS. `team_accounts_enabled`, `max_team_accounts`. |
| Types follow the server (model `Fields` + type test) | PASS. Serializer changes are paired with type updates. |
| Comments terse, why-only; no plugin or library names in core comments | PASS. |

**Post-design re-check (after Phase 1)**: PASS. No violations, so Complexity Tracking is empty. Two items to flag to stakeholders (not violations): the constitution is unfilled, and D1–D7 still need stakeholder confirmation.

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
db/migrate/                                   # one create-table migration per new table
app/models/
├── team_account.rb
├── team_account_category.rb
├── team_post_author.rb
├── team_account_session.rb
└── reviewable_team_post.rb
app/models/concerns/team_account_roleable.rb   # User#team_account?, #team_writer_of?, #team_manager_of?
app/services/team_account/
├── convert.rb  revert.rb  update_settings.rb
├── switch.rb   switch_back.rb  end_sessions.rb
└── approve_post.rb  reject_post.rb
app/controllers/team_accounts_controller.rb    # convert, revert, settings, show, switch, switch_back
app/controllers/team_notifications_controller.rb
app/serializers/team_account_serializer.rb     # + additions to CurrentUserSerializer, PostSerializer, SiteSerializer, GroupShowSerializer
lib/guardian/team_account_guardian.rb          # included in lib/guardian.rb
lib/auth/default_current_user_provider.rb      # switched-session handling
lib/post_creator.rb, lib/post_revisor.rb, lib/new_post_manager.rb  # post-as + review hold
app/jobs/regular/team_account_sweep_sessions.rb
config/site_settings.yml, config/locales/{server,client}.en.yml, config/routes.rb
frontend/discourse/app/
├── components/composer-author-picker.gjs
├── components/team-switch-banner.gjs
├── components/user-menu/team-notifications-list.gjs
├── components/group-team-tab.gjs   (+ routes/templates under routes/group/ and templates/group/)
├── services/team-accounts.js
└── admin: convert/revert action on the admin user page
frontend/discourse/tests/                     # unit, integration, acceptance
spec/{models,services,lib,requests,system}/   # mirrors the app tree
```

**Structure Decision**: Core Discourse monolith, with backend and frontend in one repository. Plugin extraction is rejected because it needs hooks in the auth provider, Guardian, PostCreator and the composer that plugins cannot cleanly provide. This follows how comparable features (anonymous mode, queued posts) live in core.

## Complexity Tracking

No constitution violations to justify.
