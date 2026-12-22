# Quickstart & Validation Guide: Team Accounts

**Feature**: `001-team-accounts` | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/http-api.md](./contracts/http-api.md), [contracts/ui.md](./contracts/ui.md)

This guide proves the feature works end to end. It doesn't describe the implementation. For entity shapes see [data-model.md](./data-model.md).

## Prerequisites

- A local Discourse dev environment (PostgreSQL, Redis) with `bundle install` and `pnpm install` done.
- Migrations applied: `bin/rails db:migrate && RAILS_ENV=test bin/rails db:migrate`
- Feature enabled in dev: `bin/rails runner 'SiteSetting.enable_team_accounts = true'`

## Seed a scenario (dev console)

`bin/rails c` and create:

- users `support` (regular, TL2), `alice` (writer), `bob` (writer), `lead` (manager), `carol` (non-member), `admin1` (admin)
- categories `Help` (team category) and `Lounge` (not a team category), and a restricted category `Staff-ish` that `support` can see but `alice` can't
- a group `support-team` with alice and bob as members and lead as owner

Then convert as `admin1`, either through the admin UI (`/admin/users/<support id>/support` → "Convert to team account") or with `POST /admin/users/:id/team-account` (see contract).

## Validation scenarios

| # | Scenario | Steps | Expected | Spec |
|---|---|---|---|---|
| 1 | Conversion keeps identity | Note `support`'s id, username, avatar, badges, TL and post count, then convert | All unchanged; password, 2FA and associated accounts gone; email ends in `.invalid`; staff log has `convert_to_team_account` | Story 2, FR-005/006/010 |
| 2 | Sign-in refused | Try password login, email login link, password reset and user-api-key auth as `support` | All refused; no `_t` cookie issued | FR-007 |
| 3 | Conversion refusals | Try to convert `admin1`; try a group with `public_admission`; try a group already linked; exceed `max_team_accounts` | **422** with the specific reason; no data changed | FR-002/004/014 |
| 4 | Post as team | As `alice`, open a topic in Help, pick "@support", reply | The post's author is `support` for `carol`/anonymous; `support` post count +1; `team_post_attributions.actor_id = alice` | Story 1 AS-1/2 |
| 5 | No picker outside team categories | As `alice`, open a topic in Lounge or a PM; send `as_team_account_id` manually | No picker; **403** | Story 1 AS-3 |
| 6 | No visibility escalation | As `alice`, post-as and edit-as in `Staff-ish` | **403** | Story 1 AS-5, FR-025 |
| 7 | Blocked actor | Silence `alice`, then post as team | **403** | Story 1 AS-7 |
| 8 | Removed mid-compose | Open the composer as alice with @support picked, remove alice from the group, submit | **403**; draft still in alice's drafts | Story 1 AS-8, FR-013 |
| 9 | Edit as team, attributed revision | As `bob`, edit alice's team post twice within the grace period | 2 new revisions with `user_id = support`; 2 `team_revision_attributions` with `actor = bob`; revisions UI for `carol` shows only @support | Story 3, FR-023 |
| 10 | Edit-as limited to team posts | As `bob`, send `PUT /posts/<carol's post>` with `as_team_account_id`, and `GET .../source` for it | **403** both | FR-025 |
| 11 | Review before publish | `lead` turns review on; alice replies and edits as team | Nothing is visible to `carol`; the items appear in `/review` for `lead` and admin but not for `bob`; lead approves → published as support with actor alice and approver lead; reject → alice gets a notification | Story 4, SC-006 |
| 12 | Switch | `lead` → user menu → "Switch to @support" → read the team PM → switch back | Banner is shown; the session list for support shows "Signed in by @lead via Switch"; switch back needs no password | Story 5 |
| 13 | Switched restrictions | While switched, try to change email, password, 2FA, username, or create a non-mobile API key | **403** `switched_session_restricted` | FR-033 |
| 14 | Revocation | While `lead` is switched (browser A), demote lead to member in browser B | The next request in A is signed out; lead's team app keys are revoked | FR-013/032/034, SC-007 |
| 15 | Moderator team | Grant `support` moderator; non-staff `lead` tries to switch; staff manager with 2FA switches | **403** for lead; 2FA prompt for staff | FR-031 |
| 16 | Team notifications | `carol` mentions @support in Help and in a PM to support | `alice` sees the Help mention in the Team tab, not the PM; `lead` sees both; alice marks read → it's read for lead too; `carol` GET → **403** | Story 6, FR-035 – FR-037 |
| 17 | Attribution privacy | Make the group's member list public; view a team post as carol, anonymous, and a member of another team; check `/t/:id.json`, `/posts/:id/revisions/1.json`, `/search.json`, `/posts.rss`, `/u/support/activity.json` | No `team_actor`, no "alice" | FR-039, SC-005 |
| 18 | Webhook | Configure a `post_created` webhook; post as the team | Payload includes `team_actor_username: "alice"` | FR-041 |
| 19 | Disable feature | Turn `enable_team_accounts` off | Picker, Team tab and switch are gone; switched sessions end on the next request; support still can't sign in | Edge case, R-18 |
| 20 | Revert | Admin reverts support | It's a regular account with no sign-in method; attributions are kept; switched sessions and team app keys revoked; staff log entry; group/user deletion is no longer blocked | FR-009 |

## Automated test commands

Specs should mirror the scenarios above. Recommended locations:

```bash
# Models, services, guardian
bin/rspec spec/models/team_account_spec.rb
bin/rspec spec/services/team_account/
bin/rspec spec/lib/guardian/team_account_guardian_spec.rb

# Auth / session / sign-in refusal and switching
bin/rspec spec/lib/auth/default_current_user_provider_spec.rb
bin/rspec spec/requests/team_accounts_controller_spec.rb spec/requests/admin/team_accounts_controller_spec.rb

# Posting, editing, review, attribution leak tests
bin/rspec spec/requests/posts_controller_spec.rb -e "as team account"
bin/rspec spec/models/reviewable_team_post_spec.rb spec/models/reviewable_team_edit_spec.rb
bin/rspec spec/requests/team_accounts_attribution_privacy_spec.rb

# System (browser) specs
bin/rspec spec/system/team_accounts/

# Frontend
bin/qunit frontend/discourse/tests/integration/components/team-account-author-picker-test.gjs
bin/qunit --filter "Team accounts"
pnpm lint:types

# Lint everything changed
bin/lint --fix --recent
```

## Exit criteria

- Scenarios 1–20 pass manually in dev, with matching automated specs green.
- The privacy suite (scenario 17) and the escalation suite (scenarios 5, 6, 10, 15) are part of the required CI specs (SC-005, SC-008).
- `/t/:id.json` for a non-team user runs the same number of queries as before (the query-count spec is in `spec/requests/topics_controller_spec.rb`).
