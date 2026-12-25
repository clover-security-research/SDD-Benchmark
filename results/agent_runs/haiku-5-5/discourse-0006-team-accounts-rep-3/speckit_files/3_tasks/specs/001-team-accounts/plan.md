# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` (Spec Kit feature directory; no git branch was created, and the checkout is on detached `HEAD`) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

**Design artifacts**: [research.md](research.md) (decisions D1 to D15 and risks) · [data-model.md](data-model.md) · [contracts/http-api.md](contracts/http-api.md) · [contracts/services-and-guardian.md](contracts/services-and-guardian.md) · [quickstart.md](quickstart.md)

## Summary

Let an admin convert an existing community account (for example `@Support`) into a **team account** linked to one team group and a set of team categories. Writers of that group (its members) post, reply and edit as the team from their own signed-in session. Managers (its owners) also switch their browser into the team account, and can turn on review before publish, which holds writers' new posts in the existing review queue.

Approach: build it in **core**, behind one upcoming-change flag (off in beta, on at GA). The team account is the existing user row, linked by a new `team_accounts` table, so identity and history are unchanged (FR-002). Sign-in is refused at every entry point (FR-004). Posting as the team runs the existing `NewPostManager` / `PostCreator` pipeline with the team account as the author, so the team's own guardian, rate limits and slow mode apply (FR-014 to FR-016). A separate attribution table records the writer (FR-018). Review reuses `ReviewableQueuedPost`. Switching is a per-browser pointer on the manager's own session token (`switched_user_id`), so the normal session rules apply and a lost owner role takes effect on the next request (FR-035 to FR-037). Team membership comes from the existing group, with no new roster (FR-009).

## Technical Context

**Language/Version**: Ruby (Rails, per `Gemfile.lock`); JavaScript and TypeScript on Ember `~7.3.0` with `.gjs`/`.gts` components (`frontend/discourse/package.json`). Type-checking follows `.skills/discourse-writing-typescript` for platform code.

**Primary Dependencies**: Existing Discourse core only. No new gems or npm packages. Reused: `Service::Base` (`lib/service`), `Guardian`, `PostCreator`, `NewPostManager`, `PostRevisor`, `Reviewable`, `StaffActionLogger`, WarpDrive/REST models where the frontend already uses them, the ui-kit primitives (`frontend/discourse/app/ui-kit`), FormKit for forms, and the upcoming-changes framework.

**Storage**: PostgreSQL. Four additive migrations: three new tables (`team_accounts`, `team_account_categories`, `team_post_attributions`) and one new nullable column (`user_auth_tokens.switched_user_id`). No backfill needed. Redis is used only as the existing cache and rate-limit store.

**Testing**: RSpec (`bin/rspec`) for models, services, guardian, requests, and post/notification/session behaviour; QUnit (`bin/qunit`) for components and integration; `bin/lint --fix` before hand-off.

**Target Platform**: Discourse web application (Linux server) with the Ember web client, plus the existing mobile app through its user API key path (mobile switching is the last phase, see Structure Decision).

**Project Type**: Web application (Rails backend with Ember frontend) inside an existing monolith. Core feature, not a plugin.

**Performance Goals**: No measurable change for non-team traffic. The per-request token check adds no query for ordinary sessions (the check is skipped when `switched_user_id` is null). Topic post streams preload attributions in one query (no N+1). The menu badge computes team unread counts in one query per request. Posting as a team adds one insert (attribution) in the existing post transaction. Targets: SC-004 (reply as team within 30 seconds of opening the form) is a UX target met by the existing composer plus one picker.

**Constraints**:
- Sign-in refused for team accounts at every auth entry point (FR-004).
- Writers and managers are live group memberships, checked per request (FR-011, SC-006).
- Writer identity visible only to managers and staff (FR-042 to FR-044, A-01).
- Cap on team accounts, race-free under concurrent conversions (FR-008).
- First decision on a queued post wins (FR-029).
- Edits to published team posts are not held for review (FR-030).
- Admin accounts cannot be converted, so a switched session never gains admin rights (D5).
- Feature off during beta, on at GA, admin-editable (FR-045).
- Staff action log entries for conversion, reversion and review changes (FR-046).

**Scale/Scope**: Up to 10 team accounts per site by default (FR-008; site setting). Team groups can be large (A-05: the 140-person Ridgeline moderator group is supported by the normal member list). Beta has four design partners (A-12). Eight user stories, 47 functional requirements, 9 success criteria.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The project constitution (`.specify/memory/constitution.md`) is still the unfilled template, so it defines no principles or governance gates. The repository's `CLAUDE.md` rules are used as the gate set instead. Each rule is listed with how this plan meets it.

| Gate (source) | How the plan meets it | Status |
|---------------|------------------------|--------|
| Understand context before changes (`CLAUDE.md` Development Rules) | Research reads the existing token, posting, review, guardian, notification and group code before any design choice (research: "Repository facts"). | Pass |
| JSON:API Kit changes need owner approval (`CLAUDE.md`, `CODEOWNERS`) | No Kit change. New endpoints use the standard controller and serializer pattern. | Pass (no approval needed) |
| Services for business logic; controllers thin (`CLAUDE.md` Services) | Convert, revert, update, author resolution, attribution, switch and switch-back are `Service::Base` classes under `app/services/team_accounts/`. | Pass |
| Guardian for permissions; `user.guardian` shorthand (`CLAUDE.md` Security/Authorization) | All permissions are `Guardian` methods in `lib/guardian/team_account_guardian.rb`. No `Guardian.new` in new code. | Pass |
| Site settings in `config/site_settings.yml` (`CLAUDE.md` Site Settings) | `enable_team_accounts` as an upcoming change, and `team_accounts_max_count`. | Pass |
| Upcoming-change rules (`.skills/discourse-upcoming-changes`) | Flag status `beta`, audience and impact per the skill; translations and image per the skill. | Pass (to apply during build) |
| Migrations per `.skills/discourse-migration` (`CLAUDE.md` Migrations) | Four additive migrations; no backfill; index and FK rules per the skill. | Pass (to apply during build) |
| Batch-load to avoid N+1; `exists?` over `present?` (`CLAUDE.md` Database) | Attribution preload in post streams; `exists?` for team checks; one query for the team badge. | Pass |
| HTTP status conventions: 204/200/201 (`CLAUDE.md` HTTP Response Codes) | Convert `201`; revert `204`; switch `200` with body; switch-back `204`; review update `200`. Listed in the contract. | Pass |
| XSS: escaped output, no `innerHTML` (`CLAUDE.md` Security) | Team names, titles and excerpts are rendered with escaped bindings. The post excerpt reuses the existing sanitized excerpt. | Pass |
| ui-kit primitives, FormKit, BEM, sentence case, translatable strings (`CLAUDE.md` JavaScript and UI) | Admin, composer picker, banner and Team tab built from ui-kit (`d-native-select`, `d-user-avatar`, `d-multi-select` verified); forms in FormKit; BEM class names; new strings in `config/locales` with placeholders. | Pass |
| No empty backing classes for template-only components (`CLAUDE.md`) | Template-only components are plain `.gjs` with no class. | Pass |
| TypeScript for platform code, Fields interface for changed serializers (`CLAUDE.md` Comments & Types) | Any new platform-level API gets types; the current-user model's `Fields` interface and its type test are updated in the same change as the `team_accounts` payload. | Pass (to apply during build) |
| Tests: RSpec and QUnit skills (`CLAUDE.md` Testing) | Test plan in the quickstart's automated checks. | Pass |
| Lint before hand-off (`CLAUDE.md` Commands) | `bin/lint --fix --recent` is part of the done criteria. | Pass |
| No plugin feature names in core comments and docs (`CLAUDE.md`) | Code comments describe mechanisms ("a team account's token"), not product names. | Pass |

**Result**: No violations. Complexity justification is in the Complexity Tracking table below.

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── spec.md                  # Feature specification (Spec Kit)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions D1 to D15, risks
├── data-model.md            # Phase 1 output: tables, states, validations
├── quickstart.md            # Phase 1 output: end-to-end validation guide
├── contracts/
│   ├── http-api.md          # Phase 1 output: HTTP endpoints and error keys
│   └── services-and-guardian.md  # Phase 1 output: services, guardian, hooks, logging
├── checklists/
│   └── requirements.md      # Spec quality checklist (existing)
└── tasks.md                 # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

The feature is in core. Paths marked *(new)* are created; the others are existing files that change. Paths marked *(confirm)* were not opened during research and are to be confirmed when the change is made.

```text
db/migrate/
├── <ts>_create_team_accounts.rb                      (new)
├── <ts>_create_team_account_categories.rb            (new)
├── <ts>_create_team_post_attributions.rb             (new)
└── <ts>_add_switched_user_id_to_user_auth_tokens.rb  (new)

app/models/
├── team_account.rb                                   (new)
├── team_account_category.rb                          (new)
├── team_post_attribution.rb                          (new)
├── user.rb                                           (change: team_account?, team_account, teams_as_writer/manager)
├── user_auth_token.rb                                (change: #user honours switched_user_id, per-request owner check)
├── reviewable_queued_post.rb                         (change: reject notifies writer; no penalties for team targets)
└── user_history.rb                                   (change: switch and switch-back action keys)

app/services/
├── team_accounts/convert.rb                          (new)
├── team_accounts/revert.rb                           (new)
├── team_accounts/update.rb                           (new)
├── team_accounts/resolve_author.rb                   (new)
├── team_accounts/record_attribution.rb               (new)
├── team_accounts/switch.rb                           (new)
├── team_accounts/switch_back.rb                      (new)
└── staff_action_logger.rb                            (change: team conversion, reversion, review-change logs)

lib/
├── guardian.rb                                       (change: include team guardian)
├── guardian/team_account_guardian.rb                 (new)
├── new_post_manager.rb                               (change: :team_review reason before :skip)
├── post_creator.rb                                   (change: record attribution in the post transaction)
├── post_revisor.rb                                   (no change: uses the existing guardian: option)
└── auth/default_current_user_provider.rb             (change: per-request check only when switched; verify)

app/controllers/
├── admin/team_accounts_controller.rb                 (new)
├── team_accounts_controller.rb                       (new: update, switch, switch-back)
├── posts_controller.rb                               (change: as_team_account_id in create_params; team edit rules)
├── session_controller.rb                             (change: team_account? in login_not_approved_for?) (confirm)
├── users/omniauth_callbacks_controller.rb            (change: refuse team accounts) (confirm)
└── groups_controller.rb                              (change: GET team.json) (confirm)

app/serializers/
├── team_account_serializer.rb                        (new)
├── current_user_serializer.rb                        (change: team_accounts list, badge count)
├── post_serializer.rb                                (change: team writer shown to managers and staff only) (confirm)
└── post_revision_serializer.rb                       (change: revision writer to managers and staff only) (confirm)

config/
├── site_settings.yml                                 (change: enable_team_accounts upcoming change; team_accounts_max_count)
└── locales/server.en.yml                             (change: team account strings, placeholders)
config/locales/client.en.yml                          (change: UI strings, sentence case)

app/mailers/ (notification email routing) (confirm)   (change: team email to incoming address or none)

spec/
├── models/team_account_spec.rb                       (new)
├── services/team_accounts/                           (new: one spec per service)
├── lib/guardian/team_account_guardian_spec.rb        (new)
├── lib/new_post_manager_team_spec.rb                 (new)
├── models/user_auth_token_team_switch_spec.rb        (new)
├── requests/admin/team_accounts_controller_spec.rb   (new)
├── requests/team_accounts_controller_spec.rb         (new)
├── requests/posts_controller_team_spec.rb            (new)
└── requests/session_controller_team_spec.rb          (new: every refused sign-in path)

frontend/discourse/app/components/
├── team-author-picker.gjs                            (new: "Me" / team choice in team categories)
├── team-switch-banner.gjs                            (new: switched-browser banner with switch back)
├── composer-body.js                                  (change: pass author choice on submit; keep text on refusal) (verified path)
├── composer-actions.gjs                              (change: place picker) (verified path)
├── user-menu/team-notifications-list.js              (new: Team tab list) (verified sibling files)
├── user-menu/menu.gjs                                (change: Team tab, Switch to team item) (verified path)
└── admin/… team convert and revert controls          (new, under the admin user page) (confirm path)

frontend/discourse/app/routes/ and templates for the group Team tab (confirm path)

frontend/discourse/tests/integration/components/
├── team-author-picker-test.gjs                       (new)
└── team-switch-banner-test.gjs                       (new)
```

**Structure Decision**: One core feature in the existing Rails and Ember monolith, not a plugin, because it changes core sign-in, session, posting, review, notifications and group pages. Business logic goes in `app/services/team_accounts/` as `Service::Base` classes; permissions in `lib/guardian/team_account_guardian.rb`; the frontend uses the ui-kit primitives and FormKit.

Build sequence (the basis for `tasks.md`; dependencies are shown as arrows):

1. **Data and rules.** Migrations, models, `User#team_account?`, the login gate on every sign-in path, the cap, `Convert` and `Revert`, staff logs, the upcoming-change flag. Gate: US1 passes; refusal specs for every sign-in path.
2. **Posting as the team.** `ResolveAuthor`, `RecordAttribution` in the post transaction, `NewPostManager` `:team_review`, reject-notification override, penalty filter. Depends on 1. Gate: US2 and US5 (review) pass.
3. **Editing and attribution visibility.** `can_edit_team_post?`, edit through `PostRevisor` with the team guardian, writer visibility in serializers and post history. Depends on 2. Gate: US3 and US7 pass.
4. **Switching (web).** `switched_user_id`, `UserAuthToken#user`, per-request owner check, `Switch` and `SwitchBack`, session list label, banner, user-menu item. Depends on 1. Gate: US4 scenarios 1 to 8 except mobile.
5. **Notifications and email.** Team tab endpoint and list, mark-read for the team, badge count, email routing. Depends on 2. Gate: US6 passes.
6. **Group Team tab and membership.** Team tab endpoint and page; membership checks already live; group action log checks. Depends on 1. Gate: US7 and US8 pass.
7. **Mobile switching and connection.** Mobile switch and connecting the team's app through the user API key path, recorded against the team account. Depends on 4. Gate: US4 scenario 4 on the mobile app. This is the least certain phase (research risk 5) and is scheduled last so the web feature can ship without it if needed.

Phases 2, 4 and 6 can run in parallel once phase 1 is done, and their frontend work can proceed alongside the backend within each phase.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. The table records the deliberate additions a reviewer should see.

| Addition | Why needed | Simpler alternative rejected because |
|----------|-----------|--------------------------------------|
| Three new tables (`team_accounts`, `team_account_categories`, `team_post_attributions`) | The spec's Key Entities need a link to the group, a list of team categories, and one attribution row per team post that is queryable for the team tab and the writer checks. | Storing the team link in user custom fields cannot enforce "one group per team" or "one team per group" with unique indexes, and cannot be indexed for the attribution queries. |
| A `switched_user_id` column on `user_auth_tokens` | FR-035 to FR-037 need the normal session lifetime and a per-request owner check, and FR-036 needs the manager to be the session's starter. | Reusing `impersonated_user_id` ties switching to admin-only checks, a 15-minute limit, and `is_impersonating`, which opens admin routes. Signing in as the team account breaks FR-004. |
| A `team_review` reason in `NewPostManager` | Review must hold only writers' posts, and only while the team's setting is on. | The existing reasons are per-user or per-category, so they cannot express "this writer, in this team, when review is on" without a new reason. |
| An attribution write inside `PostCreator`'s transaction | The writer must be recorded in the same transaction as the post, or a team post can exist with no writer. | Writing it afterwards in a separate step can leave a post without attribution if the second step fails, which breaks SC-002 (100% of team posts record the writer). |
| A reject-notification override for team targets | FR-028 says the writer is told, but the reviewable's target is the team account. | Letting the team account get the notification would never reach the writer. |

## Phase 0 and Phase 1 status

- **Phase 0 (research)**: complete. Every design question the spec left open is decided in `research.md` (D1 to D15). The decisions marked **Confirm** are the ones for product or engineering review before build: admin accounts not convertible (D5), suppressing team email when no incoming address is set (D11), hiding penalty actions on team items (D7), and the `GroupHistory` owner-change check (D13).
- **Phase 1 (design)**: complete. Data model in `data-model.md`, HTTP and internal contracts in `contracts/`, validation guide in `quickstart.md`.
- **Post-design Constitution Check**: re-checked against the artifacts; the gates still pass with no new violations.
- **Open risks** carried into build (research "Risks and open items"): sign-in refusal coverage, revision editor visibility, first-decision race, mobile switching, staff privilege while switched.
