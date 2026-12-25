# Implementation Plan: Team Accounts

**Branch**: `001-team-accounts` | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-team-accounts/spec.md`

## Summary

Convert an existing account into one that a group's members can post from, and its owners can switch into, without a shared password. Every action is checked against current group membership, and the person behind it is recorded but shown only to managers and staff.

Technical approach, with reasons in [research.md](research.md):

- **Account**: a `team_accounts` row links one user to one group. Its existence blocks direct sign-in and credentials, whatever the site setting says.
- **Posting**: `POST /posts` and `PUT /posts/:id` accept `team_account_id` and branch into services with their own parameter allow-lists. The person decides what can be read, the team account decides where it can post, and staff privileges are removed unless the person is staff.
- **Review**: a new reviewable type holds topics, replies and edits before any publishing code runs.
- **Switching**: an overlay on the manager's own session row, like the existing impersonation feature, rechecked on every request.
- **Attribution**: kept in separate tables. Existing author and editor columns always name the team, so existing public output is safe by default.

## Technical Context

**Language/Version**: Ruby on Rails (versions per `Gemfile.lock`); JavaScript and TypeScript with Ember/Glimmer

**Primary Dependencies**: Existing only: `Service::Base`, Guardian, Reviewable, MessageBus, Sidekiq, FormKit, ui-kit. No new gems or packages.

**Storage**: PostgreSQL (5 new tables, 4 altered); Redis for existing rate limits and jobs

**Testing**: RSpec (service, model, request, integration, system), QUnit, `pnpm lint:types`

**Target Platform**: Discourse web, its API, and DiscourseHub through user API keys

**Project Type**: Web application: Rails backend and Ember frontend in one repository

**Performance Goals**: No extra query for anonymous requests. With the feature off, no extra query on topic pages. With it on, at most one per topic page for attribution and one for the current user's teams.

**Constraints**: Role loss takes effect by the next request; migrations are safe while old code runs; works in read-only mode; conversion is all or nothing

**Scale/Scope**: 10 team accounts per site by default; teams of 140 or more; 65 functional requirements

No unknowns remain; each was resolved in [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it sets no gates. The project rules in `CLAUDE.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Business logic in services, permissions in Guardian | Pass | Pass: one service per operation; roles, eligibility and disclosure each have one definition |
| Owned frameworks unchanged without approval (`CODEOWNERS`) | Pass | Pass: JSON:API Kit, `lib/service`, ui-kit, ACL, upcoming-changes and the plugin API are not changed |
| Safe migrations | Pass | Pass: additive only, concurrent indexes on large tables, `db/structure.sql` updated |
| Server-side validation and authorisation | Pass | Pass: see [contracts/security-rules.md](contracts/security-rules.md) |
| ui-kit, FormKit, BEM, translatable strings | Pass | Pass: see [contracts/ui.md](contracts/ui.md) |
| Model types follow serializers | Pass | Pass: affected frontend types and their type tests change with the serializers |
| Tests for each behaviour | Pass | Pass: see [quickstart.md](quickstart.md) |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-team-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md
│   ├── security-rules.md
│   └── ui.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
app/
├── models/
│   ├── team_account.rb, team_account_category.rb
│   ├── team_post_authorship.rb, team_post_edit.rb, team_submission.rb
│   ├── reviewable_team_submission.rb
│   ├── concerns/not_owned_by_team_account.rb
│   └── (changed) user, group, user_auth_token, user_api_key, reviewable, post, post_mover,
│                 notification, user_history, web_hook, discourse_connect, credential models
├── services/
│   ├── team_account/          # convert, revert, update_settings, create_post, edit_post,
│   │   │                      # switch, switch_back, end_session, connect_app, mark_notifications_read
│   │   ├── action/            # wipe_credentials, record_authorship, submit_for_review, publish_submission
│   │   └── policy/
│   └── (changed) post_alerter, post_owner_changer, user_merger, user_destroyer,
│                 user_anonymizer, staff_action_logger, hub_push_notification_pusher
├── queries/team_account/      # notification_feed, recent_posts, metrics
├── controllers/
│   ├── team_accounts_controller.rb, team_account_notifications_controller.rb
│   ├── admin/team_accounts_controller.rb
│   └── (changed) application, posts, reviewables, users, users_email, user_api_keys
├── serializers/               # team_account*, reviewable_team_submission; (changed) post,
│                              # post_revision, current_user, web_hook_post
└── jobs/regular/              # (changed) user_email, notify_reviewable, process_post
lib/
├── team_account/              # persona, acting_guardian, posting_policy, switch_eligibility
├── guardian/team_account_guardian.rb
└── (changed) auth/default_current_user_provider, current_user, post_creator, post_revisor,
              email/receiver, email/sender
config/                        # routes, site_settings.yml, locales/{server,client}.en.yml
db/migrate/
frontend/discourse/
├── app/
│   ├── components/composer/author-picker.gjs, team-session-notice.gjs
│   ├── components/user-menu/team-notifications-list.gjs
│   ├── components/reviewable/team-submission.gjs
│   ├── routes/group/team.js, templates/group/team.gjs
│   └── (changed) models/composer.ts, models/user.ts, post menu, post metadata, history modal, header
├── admin/                     # team accounts config page, convert and revert forms, webhook opt-in
└── tests/
plugins/
├── discourse-presence/        # leave channels when composing as the team
└── discourse-policy/, discourse-ai/   # author privilege checks (research R4)
spec/                          # mirrors the above, plus integration/ and system/team_accounts/
```

**Structure Decision**: Core, following existing directories. `TeamAccount` is both the model and the namespace for its services and helpers, as `User` is today.

## Key Design Points

### Areas that need the most careful review

1. **`staff?` is checked outside Guardian.** A non-staff writer on a moderator account must run through `TeamAccount::Persona`, including in jobs that reload the post (R4).
2. **The system user counts as staff.** Attribution excludes it explicitly, or every webhook would receive identities (R10).
3. **Session code assumes one identity.** Sign-out, last-seen and the second-factor redirect each need a switched-session branch (R2).
4. **Category moderators see the whole queue for their category.** They must be excluded from team items (R7).
5. **Link previews use the last editor's access.** For team posts, the recorded person's access is used (R5).

### Requirement coverage

| Requirements | Where |
|---|---|
| FR-001–011 | `Convert`, `Revert`, credential model guard, `User` and `Group` validations; R3 |
| FR-012–016 | `TeamAccount#role_for`, called in every service |
| FR-017–024 | `CreatePost`, `PostingPolicy`, `Persona`, `ActingGuardian`; R4–R6 |
| FR-025–028 | `EditPost`, `TeamPostEdit`; R9 |
| FR-029–037 | `ReviewableTeamSubmission`, `TeamSubmission`; R7, R8 |
| FR-038–043 | Authorship tables, `can_see_team_authorship?`, `UpdateSettings`; R9, R10 |
| FR-044–054 | `UserAuthToken` overlay, `SwitchEligibility`, `ConnectApp`; R2, R13 |
| FR-055–060 | `NotificationFeed`, email allow-list; R11, R12 |
| FR-061–065 | Site settings, `UserHistory`, guards on destroy, merge and anonymise, report; R14, R15 |

### Delivery order

Each step is testable by itself, behind `enable_team_accounts`.

1. Tables, settings, roles, sign-in lock, convert and revert, admin page (Stories 1 and 10).
2. Persona, posting, attribution and disclosure tests, composer picker (Stories 2, 3 and 6).
3. Review for topics and replies, then team editing, held or direct (Stories 4 and 5).
4. Switching, session list, DiscourseHub connection (Story 7).
5. Notifications and email (Story 8), Team tab (Story 9), metrics.

Attribution ships with posting because it cannot be added to posts afterwards. The email allow-list (R12) belongs in step 1, because conversion can point the account at a shared mailbox. Sites should not convert accounts before step 4: review does not exist before step 3, and until step 4 nobody can read the team's personal messages.

## Decisions to Confirm

Made here because nobody was available. Each takes the more restrictive reading.

| Decision | Effect | Confirm with |
|---|---|---|
| Losing eligibility, or having a switched session ended by someone else, signs the manager out of that browser completely | They sign in again as themselves. Falling back silently could run a team request as the person. | Product |
| A manager who cannot read an item's topic may reject but not approve it | Narrows FR-033 so that FR-022 and FR-035 also hold | Product |
| An admin impersonating a writer or manager cannot act as the team | Attribution would otherwise name someone who did not act (FR-038) | Product |
| The account archive cannot be downloaded while switched | It includes sign-in records of other managers | Product |
| With the feature off, attribution is hidden from staff too | Follows "all team views stop"; the data is kept | Product |
| DiscourseHub receives no `one_time_password` for a team | The app must accept such a grant | Mobile |

The specification also asks the product manager and engineering lead to confirm its 12 departures from the PRD before build. That is still outstanding.

## Complexity Tracking

No gate violations to justify.
