# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Team accounts let the members of a linked group post, reply and edit as an existing account (for example @Support) without its password. Group owners (managers) can switch their browser into that account, and a team can require a manager's approval before anything is published under its name. Readers see only the team; team members and staff see "written by @actor".

Technical approach (details in [research.md](./research.md)):

- **Core feature**, gated by `enable_team_accounts` and `max_team_accounts` site settings (R-01, R-02).
- **New `team_accounts` link table** (user ↔ group, unique both ways) with team categories and a review flag (R-03).
- **Sign-in refused at the `log_on_user` chokepoint** and at every credential issuer (R-04).
- **Post-as and edit-as** are optional params on the existing `POST /posts` and `PUT /posts/:id`. Each is handled by a `Service::Base` service that checks the actor's live membership, visibility and posting block, then creates or revises **as the team account**, so posting rules, rate limits and slow mode are the team's. The actor is recorded in private attribution tables, and public authorship and revision authorship stay with the team (R-07 – R-09).
- **Review before publish** uses two new `Reviewable` types scoped to that team's managers and staff (R-10).
- **Switching** reuses the anonymous-mode session exchange, with `switched_by_user_id` on the token. Credentials are revoked immediately when the manager role ends, with a per-request check as a backstop (R-05, R-06, R-11).
- **Team notification tab** reads the team account's own notification rows, filtered per viewer (R-12).

## Technical Context

**Language/Version**: Ruby ~> 4.0 on Rails 8.1 (server); JavaScript/TypeScript with Ember 7.3 Glimmer components (`.gjs`/`.gts`) for the frontend

**Primary Dependencies**: Existing Discourse subsystems only: `Service::Base`, Guardian, `NewPostManager`/`PostCreator`/`TopicCreator`, `PostRevisor`, `Reviewable`, `Auth::DefaultCurrentUserProvider` and `AnonymousModeSession` exchange, `UserApiKey`, `SecondFactor::AuthManager`, `StaffActionLogger`, `GroupActionLogger`, MessageBus, `WebHook`. Frontend: ui-kit (`d-*`), FormKit, user-menu tabs, composer. No new gems or npm packages. JSON:API Kit is not used or changed (R-17).

**Storage**: PostgreSQL. Five new tables (`team_accounts`, `team_account_categories`, `team_post_attributions`, `team_revision_attributions`, `team_account_reviewables`) and three nullable columns (`user_auth_tokens.switched_by_user_id`, `anonymous_mode_sessions.team_account_id`, `user_api_keys.created_by_user_id`). See [data-model.md](./data-model.md). Redis only through existing MessageBus and rate limiter.

**Testing**: RSpec via `bin/rspec` (model, service, request, system specs, using fabricators and page objects); QUnit via `bin/qunit` (component and acceptance); `pnpm lint:types` for type tests; `bin/lint --fix`.

**Target Platform**: Linux server (Discourse Docker), evergreen browsers; DiscourseHub mobile app through the user-api-key flow (the mobile UI is owned by the Mobile team).

**Project Type**: Web application, a monolith with a Rails backend and an Ember frontend in the same repository.

**Performance Goals**: Zero extra queries on topic view and post create for users who aren't team members. Post-as adds ≤ 5 queries. Team notifications p95 < 300 ms. Switch round trip (switch + reload) < 10 s in total (SC-003).

**Constraints**: No cached team roles (FR-011). Actor data never leaves gated serializers (FR-039). The team account must never hold a password or sign-in credential (FR-007). Revocation happens on the very next request (FR-013). No changes to JSON:API Kit (CODEOWNERS).

**Scale/Scope**: ≤ `max_team_accounts` (default 10) teams per site. Groups of up to hundreds of members (spec example: 140 writers). The team account may have tens of thousands of notifications, which is why filtering is bounded to the newest 200 rows.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template with no ratified principles. Following the spec's Dependencies note, the gates are drawn from the repository's binding guidance in `CLAUDE.md`:

| Gate (source: CLAUDE.md) | Pre-design | Post-design | Evidence |
|---|---|---|---|
| Business logic in services (`Service::Base`), not controllers | PASS | PASS | `TeamAccount::{Convert, Revert, CreatePost, EditPost, LoadSource, UpdateSettings, Switch, SwitchBack, RevokeManagerCredentials, ListNotifications, MarkNotificationsRead}` in `app/services/team_account/` |
| Authorization through Guardian; `user.guardian`, not `Guardian.new` | PASS | PASS | New `TeamAccountGuardian` module; actor checks use `actor.guardian`, and team rules use `team_user.guardian` |
| POST/PUT/DELETE for state changes; CSRF; strong params | PASS | PASS | [contracts/http-api.md](./contracts/http-api.md); post-as param allow-list (R-08) |
| HTTP codes: 204 for no-body updates, 201 for create | PASS | PASS | Convert → 201, revert and mark-read → 204, settings → 200 with body |
| Security: no escalation, XSS-safe templates | PASS | PASS | Actor visibility and posting block checks; edit-as limited to team-authored posts; gated serializers; leak test suite (SC-005/SC-008) |
| N+1 / performance (`includes`, `exists?`) | PASS | PASS | R-19; attribution preloaded in `TopicView` |
| Migrations follow `.skills/discourse-migration` | PASS | PASS | New tables and nullable columns only, no drops; FKs and indexes listed in data-model |
| Site settings in `config/site_settings.yml` with i18n | PASS | PASS | `enable_team_accounts`, `max_team_accounts` |
| UI: ui-kit primitives, FormKit, BEM, sentence case, translatable strings | PASS | PASS | [contracts/ui.md](./contracts/ui.md) |
| Model types follow server serializer changes | PASS | PASS | `PostFields`, group and current-user types plus type tests (R-16) |
| JSON:API Kit changes need code-owner approval | PASS (not touched) | PASS | R-17 |
| Core comments don't name plugins or libraries | PASS | PASS | Applies at implementation time |

No violations, so Complexity Tracking is empty.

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
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
config/
├── site_settings.yml                         # enable_team_accounts, max_team_accounts
├── routes.rb                                 # /team-accounts/*, /admin/users/:id/team-account
└── locales/{server,client}.en.yml

db/migrate/
└── 2026121xxxxxxx_create_team_accounts.rb (+ attribution, reviewable-scope, column additions)

app/
├── models/
│   ├── team_account.rb, team_account_category.rb
│   ├── team_post_attribution.rb, team_revision_attribution.rb, team_account_reviewable.rb
│   ├── reviewable_team_post.rb, reviewable_team_edit.rb
│   ├── user.rb, group.rb, group_user.rb       # associations, validations, delete guards
│   ├── reviewable.rb                         # viewable_by: team-manager scope
│   ├── anonymous_mode_session.rb             # team_account_id on exchange pointer
│   ├── user_api_key.rb, user_api_key_scope.rb # created_by_user_id, :team_accounts scope
│   ├── notification.rb, user_history.rb       # new enum values
├── services/team_account/
│   ├── convert.rb, revert.rb, update_settings.rb
│   ├── create_post.rb, edit_post.rb, load_source.rb
│   ├── switch.rb, switch_back.rb, revoke_manager_credentials.rb
│   ├── list_notifications.rb, mark_notifications_read.rb
│   └── policy/ (member.rb, manager.rb, eligible_topic.rb, actor_not_blocked.rb)
├── controllers/
│   ├── team_accounts_controller.rb
│   ├── admin/team_accounts_controller.rb
│   ├── posts_controller.rb                    # delegate when as_team_account_id present
│   ├── users_controller.rb, user_api_keys_controller.rb, session_controller.rb # switched-session + sign-in guards
├── serializers/
│   ├── team_account_serializer.rb, team_account_detail_serializer.rb
│   ├── post_serializer.rb, web_hook_post_serializer.rb, current_user_serializer.rb
│   ├── user_auth_token_serializer.rb, reviewable_team_post_serializer.rb, reviewable_team_edit_serializer.rb
├── jobs/
│   ├── regular/revoke_all_team_switched_sessions.rb
│   └── scheduled/clean_up_team_account_credentials.rb
└── services/staff_action_logger.rb            # log_* methods for team actions

lib/
├── guardian/team_account_guardian.rb          # included into Guardian
├── auth/default_current_user_provider.rb      # log_on_user guard, team_switch exchange, per-request switched check
├── new_post_manager.rb                        # team review handler
├── post_creator.rb                            # team_account/team_actor opts → attribution in txn
├── post_revisor.rb                            # team_actor opt → revision attribution in txn
├── second_factor/actions/switch_to_team_account.rb
└── topic_view.rb                              # attribution preload for members/staff

frontend/discourse/app/
├── components/
│   ├── composer/team-account-author-picker.gjs
│   ├── team-account-switch-banner.gjs
│   ├── post/team-account-attribution.gjs
│   ├── user-menu/team-notifications-list.js
│   └── modal/convert-to-team-account.gjs
├── routes/group-team.js, templates/group/team.gjs, components/group-team/*.gjs
├── models/post.ts, models/group.ts            # Fields interfaces updated
├── services/composer.js, models/composer.js   # asTeamAccountId
└── admin/ (user page actions)

frontend/discourse/type-tests/models/           # post, group type tests

spec/
├── fabricators/team_account_fabricator.rb
├── models/ (team_account, reviewable_team_post/edit, group, user)
├── services/team_account/*_spec.rb
├── lib/guardian/team_account_guardian_spec.rb, lib/auth/default_current_user_provider_spec.rb
├── requests/ (team_accounts_controller, admin/team_accounts_controller, posts_controller, attribution privacy)
└── system/team_accounts/ (+ page objects in spec/system/page_objects/)

frontend/discourse/tests/
├── integration/components/team-account-*-test.gjs
└── acceptance/team-accounts-test.js
```

**Structure Decision**: Discourse's existing monolith layout. Server code lives in `app/` and `lib/`, specs in `spec/`, and the Ember frontend in `frontend/discourse/app` with tests in `frontend/discourse/tests`. There is no new top-level project or plugin (R-01).

## Implementation phases (input for `/speckit-tasks`)

1. **Foundation**: site settings, migrations, models and validations, Guardian module, fabricators, and sign-in refusal (FR-001, FR-002, FR-007, FR-008, FR-011, FR-014 – FR-016).
2. **Story 2, convert and revert (P1)**: services, admin controller and UI, staff logs, delete/anonymize/merge guards.
3. **Story 1, post as team (P1)**: `CreatePost`, `PostCreator` attribution, composer picker, draft handling, API scope.
4. **Story 3, edit as team (P2)**: `EditPost`, `LoadSource`, `PostRevisor` attribution, post menu.
5. **Story 4, review before publish (P2)**: reviewable types, `viewable_by` scoping, approve/reject, notifications.
6. **Story 5, switching (P2)**: exchange, banner, restrictions, 2FA, revocation hooks, per-request backstop, app keys.
7. **Story 6, team notifications (P3)**: list, totals, mark read, MessageBus, email suppression.
8. **Story 7/8, Team tab, attribution display, self-service membership (P3)**: group tab, serializer gating, webhooks, membership rules.
9. **Hardening**: privacy and escalation suites, query-count specs, feature-disable path, lint, types.

## Risks & mitigations

| Risk | Mitigation |
|---|---|
| A missed sign-in path issues a team-account credential | Single `log_on_user` guard, guards at each credential issuer, and a request spec per sign-in method (quickstart #2) |
| Actor leak through a serializer added later | Actor data lives only in separate tables, behind one gated serializer method; the privacy suite is in CI |
| Privilege escalation through the team account's guardian | Actor visibility and posting-block checks run first; the post-as allow-list; edit-as only on team-authored posts; non-posting abilities never routed (FR-021) |
| Exchange changes regress anonymous mode | Only additive changes; existing anonymous-mode specs must stay green, plus new interleaving specs |
| Spec deviations from the PRD not yet ratified | Listed in spec Assumptions and research; flagged for product/security confirmation, and the design can loosen them without a schema change |

## Complexity Tracking

No Constitution Check violations, so nothing to justify.
