# Quickstart & Validation Guide: Team Accounts

**Feature**: `001-team-accounts` | **Plan**: [plan.md](./plan.md)

This guide shows how to prove the feature works end to end. It does not define behaviour. For endpoint shapes see [contracts/http-api.md](./contracts/http-api.md), for UI placement see [contracts/ui.md](./contracts/ui.md), and for tables and role rules see [data-model.md](./data-model.md).

## Prerequisites

- A Discourse dev environment with this branch checked out, using `bundle` and `pnpm` as usual.
- Run `bin/rake db:migrate` so the new `team_*` tables exist.
- Enable the feature:
  `bin/rails runner 'SiteSetting.enable_team_accounts = true'`
- Seed data (console or fabricators):
  - Users `admin1` (admin), `support` (regular account with posts, a badge and a title), `alice`, `bob`, `carol` (regular), and `mod1` (moderator).
  - Categories `help` and `general`.
  - A group `support-team` (no free joining) with `alice` as a member and `bob` as an owner.

## Automated checks

Run the specs and tests for each area. Spec file names follow the layout in [plan.md](./plan.md#project-structure).

```bash
# Models and services: conversion, revert, roles, switches
bin/rspec spec/models/team_account_spec.rb spec/services/team_accounts/
bin/rspec spec/lib/team_accounts/ spec/lib/guardian/team_acting_spec.rb

# Request specs: posting/editing as the team, switching, notifications, admin endpoints
bin/rspec spec/requests/team_accounts_controller_spec.rb \
          spec/requests/admin/team_accounts_controller_spec.rb \
          spec/requests/posts_controller_spec.rb -e "team account"

# Sign-in refusal across every method
bin/rspec spec/requests/session_controller_spec.rb -e "team account" \
          spec/requests/users_controller_spec.rb -e "team account" \
          spec/requests/omniauth_callbacks_controller_spec.rb -e "team account"

# Review queue
bin/rspec spec/models/reviewable_team_post_edit_spec.rb spec/models/reviewable_queued_post_spec.rb -e "team"

# Attribution privacy matrix (anonymous / member / writer / staff)
bin/rspec spec/serializers/post_serializer_spec.rb spec/serializers/post_revision_serializer_spec.rb -e "team_writer"

# System specs (browser)
bin/rspec spec/system/team_accounts/

# Frontend
bin/qunit --filter "/team account/i"

# Lint the changed files
bin/lint --fix --recent
```

**Expected**: all green. The privacy and capability specs back SC-003, SC-005, SC-006 and SC-007. They must contain explicit **negative** cases for every row in the scenario table below.

## Manual end-to-end scenarios

Run `bin/ember-cli` and `bin/rails s`, then sign in as each user in turn. A second browser profile makes it easy to stay signed in as two users at once.

| # | Story | Steps | Expected outcome |
|---|---|---|---|
| 1 | US2 convert | As `admin1`: **Admin → Users → support → Convert to team account**, choose `support-team` and the `help` category | Account keeps posts, badges and title. The staff action log shows `team_account_convert`. Password, email-link, reset and social sign-in as `support` all fail |
| 2 | US2 refusals | Try to convert `admin1`, convert `carol` using `support-team`, convert using a group with free joining, and convert an 11th account | Each attempt is refused with a message |
| 3 | US1 post as team | As `alice`, reply in a `help` topic and choose **@support** in the picker | The post shows @support as author and support's post count goes up. As `alice`, open the composer in `general`: no picker. A `curl` POST with `team_account_id` to a `general` topic → 403 |
| 4 | US1 PM refusal | As `alice`, start a PM or reply to a PM that support is in, sending `team_account_id` directly | 403. No picker in the UI |
| 5 | US1 closed topic | Close a `help` topic. Make support TL4 (closed topics allow TL4 replies). `alice` replies as @support | Accepted |
| 6 | US3 edit as team | As `alice`, edit an older @support post | The edit is saved. Revision history as `carol` shows @support, and as `alice` or `mod1` shows "Edited by @alice" |
| 7 | US3 no moderation leak | As `alice`, use `?team_account_id=` to request: `GET /posts/<carol's post>.json`, a @support post in a PM, a deleted @support post, and a whisper. Then make support a moderator: `alice` (not staff) loses all team abilities and is listed under "needs staff status" | Every request → 403 with no content |
| 8 | US4 review | As `bob`, turn on **Review before publish** on the Team tab. `alice` posts and then edits as @support | Both are queued and nothing changes publicly. `bob` sees only these items in `/review` and approves them; they publish as @support with "Written by @alice". A manager's own post publishes directly |
| 9 | US5 switch | As `bob`: **user menu → Switch to @support** | The banner shows. The PM inbox is readable. Email, password, 2FA and API keys are unavailable. The security page shows "Signed in by @bob via Switch". **Switch back** returns to `bob` without a password |
| 10 | US5 revocation | While `bob` is switched, `admin1` removes his group ownership | `bob`'s next request as support is signed out, within one minute (SC-007) |
| 11 | US6 team tab | `carol` mentions @support publicly and in a PM | `alice`'s Team tab shows the public mention only. `bob` sees both. `alice` marks it read, and it is read for `bob` |
| 12 | US7 privacy | Make `support-team` members public. View a team post as `carol` and as anonymous; inspect `/t/<id>.json`, `/posts/<id>/revisions/…`, and `/posts.rss` | No writer appears anywhere |
| 13 | Disable | `SiteSetting.enable_team_accounts = false` | Picker, Edit-as, Switch, Team tab and banner disappear, and switched sessions are signed out. Re-enabling restores the team |
| 14 | US2 revert | `admin1` reverts support with a new email and a reset | Switches end and the password reset email is sent. The staff action log shows `team_account_revert` |

## API smoke test (FR-018)

```bash
# Writer acting via an admin "All users" key with write scope → succeeds
curl -X POST "$BASE/posts.json" -H "Api-Key: $KEY" -H "Api-Username: alice" \
  --form-string "topic_id=$HELP_TOPIC" --form-string "raw=Hello from the team" \
  --form-string "team_account_id=$TEAM_ID"
# Same with a global:read key → 403
```
